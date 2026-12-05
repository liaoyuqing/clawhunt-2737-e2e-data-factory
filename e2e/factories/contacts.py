"""会员企业联系人工厂。

姓名形如 测试甲 01：固定「测试」前缀 + 天干 + 两位序号，
这样在页面上、日志里、截图里都能一眼看出是工厂数据。
"""

from __future__ import annotations

import random
from typing import Any, Dict, Mapping

from faker import Faker

from .base import Factory
from .labels import HEAVENLY_STEMS
from .phone import SLOT_CONTACT, fictional_phone, is_fictional_phone

#: 姓名前缀，需求硬约束：所有联系人姓名以「测试」开头
NAME_PREFIX = "测试"

#: 联系人职务字典：(编码, 名称, 是否决策人候选)
CONTACT_TITLES = (
    ("ceo", "总经理", True),
    ("cfo", "财务负责人", True),
    ("admin", "行政主管", False),
    ("hr", "人事经理", False),
    ("ops", "运营经理", False),
    ("bd", "商务拓展", False),
)


class ContactFactory(Factory):
    """会员企业联系人。"""

    kind = "contact"
    endpoint = "/crm/contacts"
    label = "联系人"

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        title_code, title_name, decision_hint = CONTACT_TITLES[index % len(CONTACT_TITLES)]
        stem = HEAVENLY_STEMS[(index // len(CONTACT_TITLES)) % len(HEAVENLY_STEMS)]
        name = NAME_PREFIX + stem + " " + str(index % 100 + 1).rjust(2, "0")
        return {
            "name": name,
            "company_index": index % 100,
            "title_code": title_code,
            "title": title_name,
            "is_decision_maker": bool(decision_hint and index % 2 == 0),
            "phone": fictional_phone(SLOT_CONTACT, index % 1000),
            "email": "test" + str(index + 1).rjust(3, "0") + "@example.test",
            "wechat_bound": index % 3 != 0,
            "preferred_contact": "phone" if index % 2 == 0 else "email",
            "status": "active",
        }

    def validate(self, record: Mapping[str, Any]) -> None:
        name = str(record.get("name", ""))
        if not name.startswith(NAME_PREFIX):
            raise ValueError("联系人姓名必须以「测试」开头: " + name)
        if not is_fictional_phone(str(record.get("phone", ""))):
            raise ValueError("联系方式必须来自虚构号段: " + str(record.get("phone")))
        email = str(record.get("email", ""))
        if email.count("@") != 1 or not email.endswith(".test"):
            raise ValueError("邮箱必须是 .test 保留域: " + email)
