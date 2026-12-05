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
