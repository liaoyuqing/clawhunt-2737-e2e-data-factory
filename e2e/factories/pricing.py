"""价格规则表样例：会籍档位 × 空间类型 × 租期 × 付款方式。

口径
----
* 金额一律以「分」为整数，全过程用整数运算，不出现浮点误差；
* 组合空间是 4 档 × 3 类型 × 4 租期 × 4 付款方式 = 192 条，是一条规则一行的
  长表（而不是"每类一个价"的宽表），落库后按 (tier, space_type, term, payment)
  建唯一约束即可；
* 共享空间不计费（billable=False、金额 0），因为它已经包含在会籍权益里，
  与"不计出租率"是同一套运营口径；
* 折扣拆成两个可解释的部分：租期折扣 term_discount_bp 与付款方式折扣
  payment_discount_bp，两者相乘再四舍五入——出了问题能定位到是哪一层算错。

bp 是 basis point（万分之一），10000 bp = 不打折。
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Mapping

from faker import Faker

from .base import Factory
from .labels import MEMBERSHIP_TIERS, PAYMENT_METHODS, SPACE_TYPES, TERMS_MONTHS
from .phone import SLOT_PRICING, fictional_phone

#: 各空间类型的月度基准价（分）：独立办公室 12000 元、开放工位 1800 元、共享空间不计费
BASE_MONTH_CENTS = {
    "private_office": 12000 * 100,
    "open_desk": 1800 * 100,
    "shared_space": 0,
}

#: 会籍档位加价系数（bp）
TIER_FACTOR_BP = {
    "basic": 10000,
    "standard": 11500,
    "premium": 13500,
    "enterprise": 16000,
}

#: 租期折扣（bp）：租得越久越便宜
TERM_DISCOUNT_BP = {1: 10000, 3: 9800, 6: 9500, 12: 9000}

#: 付款方式折扣（bp）：一次性付得越多越便宜
PAYMENT_DISCOUNT_BP = {
    "monthly": 10000,
    "quarterly": 9700,
    "semiannual": 9400,
    "annual": 9000,
}

BP = 10000


class PricingFactory(Factory):
    """价格规则。index 在 192 个组合里循环，因此 build_many(192) 正好是一张完整价格表。"""

    kind = "pricing"
    endpoint = "/space/price-rules"
    label = "价格规则"

    def matrix(self) -> List[Dict[str, Any]]:
        """完整组合空间（不含 run_id 等信封字段），便于测试直接比对形状。"""
        combos = []
        for tier_code, tier_name in MEMBERSHIP_TIERS:
            for type_code, type_name in SPACE_TYPES:
                for term in TERMS_MONTHS:
                    for pay_code, pay_name in PAYMENT_METHODS:
                        combos.append(
                            {
                                "tier": tier_code,
                                "tier_name": tier_name,
                                "space_type": type_code,
                                "space_type_name": type_name,
                                "term_months": term,
                                "payment_method": pay_code,
                                "payment_method_name": pay_name,
                            }
                        )
        return combos

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        combo = self.matrix()[index % 192]
        type_code = combo["space_type"]
        tier = combo["tier"]
        term = combo["term_months"]
        pay = combo["payment_method"]

        billable = BASE_MONTH_CENTS[type_code] > 0
        base = BASE_MONTH_CENTS[type_code]
        tier_bp = TIER_FACTOR_BP[tier]
        term_bp = TERM_DISCOUNT_BP[term]
        pay_bp = PAYMENT_DISCOUNT_BP[pay]

        # 全程整数：先折算单月价，再乘租期得到该规则的总价
        month_cents = base * tier_bp * term_bp * pay_bp // (BP ** 3) if billable else 0
        total_cents = month_cents * term

        return {
            "rule_key": "-".join([tier, type_code, "t" + str(term), pay]),
            "tier": tier,
            "tier_name": combo["tier_name"],
            "space_type": type_code,
            "space_type_name": combo["space_type_name"],
            "term_months": term,
            "payment_method": pay,
            "payment_method_name": combo["payment_method_name"],
            "billable": billable,
            "base_month_cents": base,
            "tier_factor_bp": tier_bp,
            "term_discount_bp": term_bp,
            "payment_discount_bp": pay_bp,
            "month_cents": month_cents,
            "total_cents": total_cents,
            # 押金按 2 个月计（共享空间为 0）
            "deposit_cents": month_cents * 2,
            "currency": "CNY",
            "effective_from": "2026-01-01",
            "effective_to": "2026-12-31",
            "version": 1,
            "phone": fictional_phone(SLOT_PRICING, index % 1000),
        }

    def validate(self, record: Mapping[str, Any]) -> None:
        for field in ("base_month_cents", "month_cents", "total_cents", "deposit_cents"):
            value = record.get(field)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(field + " 必须是非负整数（分）: " + repr(value))
        if record.get("term_months") not in TERMS_MONTHS:
            raise ValueError("租期必须是 1/3/6/12 个月之一")
        if not record.get("billable") and record.get("month_cents") != 0:
            raise ValueError("不计费的空间类型金额必须为 0")
        if record.get("billable") and record.get("month_cents") <= 0:
            raise ValueError("计费空间类型的单月金额必须 > 0")
        if record.get("total_cents") != record.get("month_cents") * record.get("term_months"):
            raise ValueError("总价必须等于单月价 × 租期")
