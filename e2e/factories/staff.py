"""员工账号工厂：7 类角色 + 登录链路。

需求把员工账号分成 7 类：招商顾问、运营主管、会所负责人、会员经理、前台、财务、管理员。
create_staff 在落库后会再调一次 POST /auth/login 验证账号可用，
无客户测试环境时由 StubApiClient 返回 token（见 README 的说明）。
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Mapping, Optional

from faker import Faker

from .base import Factory
from .phone import SLOT_STAFF, fictional_phone

#: 7 类角色：(编码, 中文名, 数据范围, 默认部门)
STAFF_ROLES = (
    ("leasing_advisor", "招商顾问", "site:leads", "招商部"),
    ("ops_supervisor", "运营主管", "site:operations", "运营部"),
    ("club_manager", "会所负责人", "site:club", "会所"),
    ("member_manager", "会员经理", "site:members", "会员中心"),
    ("receptionist", "前台", "site:frontdesk", "前台"),
    ("finance", "财务", "org:finance", "财务部"),
    ("admin", "管理员", "org:all", "信息技术部"),
)

ROLE_BY_CODE = dict((row[0], row) for row in STAFF_ROLES)
ROLE_CODES = tuple(row[0] for row in STAFF_ROLES)

#: 登录端点，与 ApiClient 的约定
LOGIN_PATH = "/auth/login"


class StaffFactory(Factory):
    """员工账号。"""

    kind = "staff"
    endpoint = "/iam/users"
    label = "员工账号"

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        role_code, role_name, scope, department = STAFF_ROLES[index % len(STAFF_ROLES)]
        seq = index // len(STAFF_ROLES)
        # 姓用 Faker zh_CN 的姓氏库，名用固定的「示 + 序号」：
        # 既有本地化的中文姓名观感，又能一眼看出是工厂数据。
        surname = fk.last_name()
        given = "示" + str(index % 90 + 1).rjust(2, "0")
        username = "e2e_" + role_code + "_" + str(seq + 1).rjust(2, "0")
        return {
            "name": surname + given,
            "username": username,
            "role_code": role_code,
            "role_name": role_name,
            "department": department,
            "data_scope": scope,
            "phone": fictional_phone(SLOT_STAFF, index % 1000),
            "email": username + "@example.test",
            "login_name": username,
            # 初始口令只用于本次联调的可抛弃账号
            "initial_password": "E2e-Stub-" + str(index % 100).rjust(2, "0"),
            "status": "active",
        }

    def validate(self, record: Mapping[str, Any]) -> None:
        if record.get("role_code") not in ROLE_BY_CODE:
            raise ValueError("角色必须是 7 类之一: " + str(record.get("role_code")))

    # ------------------------------------------------------------------ 落库 + 登录

    def create(self, api: Any, index: int = 0, overrides: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        merged = super(StaffFactory, self).create(api, index, overrides)
        # 建号成功后立刻登录，验证账号在 IAM 侧真的可用；token 直接挂在返回记录上，
        # 调用方拿到的就是"可用的登录态"，不用再自己拼一次请求。
        login = api.post(
            LOGIN_PATH,
            {"username": merged["username"], "password": merged["initial_password"]},
        )
        merged["login_token"] = login.get("token")
        merged["login_ok"] = bool(login.get("token"))
        return merged

    def create_all_roles(self, api: Any) -> List[Dict[str, Any]]:
        """7 类各 1 个账号，并逐个登录；返回 7 条记录。"""
        return [self.create(api, i) for i in range(len(STAFF_ROLES))]
