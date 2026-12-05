"""AC4：7 类员工各生成 1 个账号并成功登录。"""

import pytest

from e2e.factories import (
    LOGIN_PATH,
    ROLE_CODES,
    STAFF_ROLES,
    ApiError,
    StaffFactory,
    StubApiClient,
)


def test_ac4_seven_roles_login_once_each():
    factory = StaffFactory(seed="e2e-2737")
    stub = StubApiClient()
    accounts = factory.create_all_roles(stub)

    assert len(accounts) == 7
    assert [a["role_code"] for a in accounts] == list(ROLE_CODES)
    assert len(set(a["username"] for a in accounts)) == 7

    logins = stub.calls_to(LOGIN_PATH)
    assert len(logins) == 7, "7 个账号应当各登录一次"
    assert all(a["login_ok"] for a in accounts)
    assert all(a["login_token"] for a in accounts)
    assert len(set(a["login_token"] for a in accounts)) == 7
    for _, payload, response in logins:
        assert payload["username"].startswith("e2e_")
        assert payload["password"]
        assert response["token"].startswith("stub-token-")


def test_ac4_role_list_is_exactly_seven():
    assert len(STAFF_ROLES) == 7
    names = [row[1] for row in STAFF_ROLES]
    assert names == ["招商顾问", "运营主管", "会所负责人", "会员经理", "前台", "财务", "管理员"]


def test_staff_records_carry_call_sequence():
    stub = StubApiClient()
    StaffFactory(seed="e2e-2737").create_all_roles(stub)
    # 每个账号是「先建用户、再登录」两次调用
    assert stub.count() == 14
    assert stub.paths()[:2] == ["/iam/users", LOGIN_PATH]


def test_login_failure_propagates():
    factory = StaffFactory(seed="e2e-2737")
    stub = StubApiClient(fail_on=(LOGIN_PATH, 401))
    with pytest.raises(ApiError):
        factory.create(stub, 0)


def test_staff_second_batch_gets_new_usernames():
    factory = StaffFactory(seed="e2e-2737")
    stub = StubApiClient()
    first = factory.create_all_roles(stub)
    second = [factory.create(stub, i) for i in range(7, 14)]
    assert set(a["username"] for a in first).isdisjoint(a["username"] for a in second)
    assert [a["role_code"] for a in second] == list(ROLE_CODES)

def test_batch_rotates_roles_for_any_count():
    """任意批量 N 下，角色按 index % 7 轮转：前 min(N,7) 类必被覆盖，各类数量差 <= 1。

    这条正面回答「N 不是 7 的倍数时会不会漏角色」：只要 N >= 7 就必然 7 类齐全，
    N < 7 时覆盖的是序号靠前的 min(N,7) 类，且任意两类数量最多相差 1。
    """
    from collections import Counter

    factory = StaffFactory(seed="e2e-2737")
    for count in (1, 3, 7, 8, 14, 100):
        records = factory.build_many(count)
        assert len(records) == count, "build_many(" + str(count) + ") 条数不对: " + str(len(records))

        expected_roles = set(ROLE_CODES[: min(count, 7)])
        actual_roles = set(r["role_code"] for r in records)
        assert actual_roles == expected_roles, (
            "N=" + str(count) + " 角色集合不符，期望 " + str(sorted(expected_roles))
            + " 实际 " + str(sorted(actual_roles))
        )

        counts = Counter(r["role_code"] for r in records)
        for role in ROLE_CODES:
            counts.setdefault(role, 0)
        spread = max(counts.values()) - min(counts.values())
        assert spread <= 1, "N=" + str(count) + " 各类数量差应 <= 1，实际计数: " + str(dict(counts))

        if count == 7:
            assert set(counts.values()) == {1}, "N=7 时每类应恰好 1 个，实际计数: " + str(dict(counts))

    stub = StubApiClient()
    accounts = factory.create_all_roles(stub)
    assert len(accounts) == 7, "create_all_roles 应恰好 7 条，实际: " + str(len(accounts))
    created_roles = [a["role_code"] for a in accounts]
    assert set(created_roles) == set(ROLE_CODES), (
        "create_all_roles 未覆盖全部 7 类，实际: " + str(sorted(set(created_roles)))
    )
    assert len(set(created_roles)) == 7, "create_all_roles 的 7 条角色必须互不相同，实际: " + str(created_roles)
