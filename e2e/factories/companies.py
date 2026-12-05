"""会员企业工厂。

名称形如 示例甲科技有限公司（虚构），统一社会信用代码按 GB 32100-2015 生成，
产业方向与产业标签取自 labels.INDUSTRY_LABELS 字典。
"""

from __future__ import annotations

import datetime as _dt
import random
from typing import Any, Dict, Mapping

from faker import Faker

from .base import Factory
from .labels import (
    HEAVENLY_STEMS,
    INDUSTRY_BY_CODE,
    INDUSTRY_LABELS,
    MEMBERSHIP_TIERS,
    SYNTHETIC_REGIONS,
)
from .phone import SLOT_COMPANY, fictional_phone
from .uscc import is_valid_uscc, make_uscc

#: 企业名后缀，需求硬约束：所有企业名以「（虚构）」结尾
NAME_SUFFIX = "（虚构）"
NAME_PREFIX = "示例"
NAME_TAIL = "有限公司"

#: 会员企业状态（active 占多数，便于造"正常会员"为主的数据集）
COMPANY_STATUSES = ("active", "active", "active", "suspended", "exited")


class CompanyFactory(Factory):
    """会员企业。"""

    kind = "company"
    endpoint = "/crm/companies"
    label = "会员企业"

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        industry_code, name_word, tags = INDUSTRY_LABELS[index % len(INDUSTRY_LABELS)]
        # 名字里的天干按 index 走：12 产业 × 10 天干 = 120 种组合，100 条内不重名
        stem = HEAVENLY_STEMS[(index // len(INDUSTRY_LABELS)) % len(HEAVENLY_STEMS)]
        region_code, region_name = SYNTHETIC_REGIONS[index % len(SYNTHETIC_REGIONS)]
        tier_code, tier_name = MEMBERSHIP_TIERS[index % len(MEMBERSHIP_TIERS)]

        # 产业词本身就是公司名的行业段：示例甲科技有限公司（虚构）、示例乙商贸有限公司（虚构）……
        name = NAME_PREFIX + stem + name_word + NAME_TAIL + NAME_SUFFIX
        uscc = make_uscc("9", "1", region_code, self.org_body_for(index))

        return {
            "name": name,
            "short_name": NAME_PREFIX + stem + name_word,
            "uscc": uscc,
            "industry_code": industry_code,
            "industry_label": name_word + "业",
            "industry_tags": list(tags),
            "region_code": region_code,
            "region_name": region_name,
            "member_tier": tier_code,
            "member_tier_name": tier_name,
            "member_no": "M" + region_code[:2] + "-" + str(index + 1).rjust(4, "0"),
            "phone": fictional_phone(SLOT_COMPANY, index % 1000),
            "employee_count": 5 + (index * 7) % 96,
            # 注册资本以「分」存整数：100 万 - 999.99 万
            "registered_capital_cents": (100 * 10000 + (index * 37) % 900 * 10000) * 100,
            "joined_on": self.joined_on(index),
            "status": COMPANY_STATUSES[index % len(COMPANY_STATUSES)],
            "is_fictional": True,
        }

    def org_body_for(self, index: int) -> str:
        """把 index 映射成 8 位组织机构代码本体。

        前 3 位是 99 虚构段 + 2 位区域标记，后 3 位是序号，因此 1000 条内两两不同。
        """
        return "99101" + str(index + 1).rjust(3, "0")[:3]

    def joined_on(self, index: int) -> str:
        """入会日期：以 2024-01-08 为基准按 index 平推，不含随机与系统时钟。"""
        base = _dt.date(2024, 1, 8)
        return (base + _dt.timedelta(days=(index * 13) % 700)).isoformat()

    def validate(self, record: Mapping[str, Any]) -> None:
        name = str(record.get("name", ""))
        if not name.endswith(NAME_SUFFIX):
            raise ValueError("企业名必须以「（虚构）」结尾: " + name)
        if not is_valid_uscc(str(record.get("uscc", "")), strict=True):
            raise ValueError("统一社会信用代码不合法: " + str(record.get("uscc")))
        if record.get("industry_code") not in INDUSTRY_BY_CODE:
            raise ValueError("产业方向必须在标签字典内: " + str(record.get("industry_code")))
        tags = record.get("industry_tags") or []
        if not isinstance(tags, list) or not tags:
            raise ValueError("产业标签不能为空")
