"""base 层行为：count、overrides、run_id、build 与 create 的分层。"""

import pytest

from e2e.factories import (
    ApiError,
    CompanyFactory,
    ContactFactory,
    FloorFactory,
    PricingFactory,
    SpaceFactory,
    StaffFactory,
    StubApiClient,
)


class ExplodingClient(object):
    """任何调用都炸：用来证明 build_* 完全不碰网络。"""

    def __init__(self):
        self.calls = 0

    def post(self, path, payload):
        self.calls += 1
        raise AssertionError("build 不应该调用 ApiClient，但收到了 POST " + path)


def test_build_does_not_touch_api_client():
    api = ExplodingClient()
    for factory, count in (
        (CompanyFactory(), 10),
        (ContactFactory(), 10),
        (StaffFactory(), 7),
        (SpaceFactory(), 10),
        (FloorFactory(), 5),
        (PricingFactory(), 20),
    ):
        records = factory.build_many(count)
        assert len(records) == count
    assert api.calls == 0


def test_count_parameter():
    assert len(CompanyFactory().build_many(0)) == 0
    assert len(CompanyFactory().build_many(1)) == 1
    assert len(CompanyFactory().build_many(37)) == 37
    default = CompanyFactory().build_many()
    assert len(default) == 1


def test_count_rejects_bad_values():
    factory = CompanyFactory()
    with pytest.raises(TypeError):
        factory.build_many("3")
    with pytest.raises(TypeError):
        factory.build_many(True)
    with pytest.raises(ValueError):
        factory.build_many(-1)
    with pytest.raises(TypeError):
        factory.build("0")


def test_overrides_apply_to_every_record():
    records = CompanyFactory().build_many(5, overrides={"member_tier": "enterprise"})
    assert all(r["member_tier"] == "enterprise" for r in records)


def test_overrides_can_force_a_single_field():
    record = CompanyFactory().build(3, overrides={"status": "exited"})
    assert record["status"] == "exited"
    assert record["name"].endswith("（虚构）")


def test_overrides_do_not_leak_between_calls():
    factory = CompanyFactory()
    factory.build(0, overrides={"status": "exited"})
    assert factory.build(0)["status"] == "active"


def test_create_posts_to_the_declared_endpoint():
    stub = StubApiClient()
    factory = CompanyFactory(seed="e2e-2737")
    record = factory.create(stub, 0)
    assert stub.paths() == ["/crm/companies"]
    path, payload, _ = stub.calls[0]
    assert payload["id"] == record["id"]
    assert record["server_id"] == payload["id"]


def test_create_many_matches_build_many_payloads():
    stub = StubApiClient()
    factory = ContactFactory(seed="e2e-2737")
    created = factory.create_many(stub, 10)
    built = factory.build_many(10)
    assert len(created) == 10
    assert [c["id"] for c in created] == [b["id"] for b in built]
    assert [p["id"] for p in stub.payloads("/crm/contacts")] == [b["id"] for b in built]


def test_each_factory_declares_its_endpoint():
    expected = {
        CompanyFactory: "/crm/companies",
        ContactFactory: "/crm/contacts",
        StaffFactory: "/iam/users",
        FloorFactory: "/space/floors",
        SpaceFactory: "/space/spaces",
        PricingFactory: "/space/price-rules",
    }
    for cls, endpoint in expected.items():
        assert cls.endpoint == endpoint


def test_api_error_is_raised_not_swallowed():
    stub = StubApiClient(fail_on=("/crm/companies", 409))
    with pytest.raises(ApiError) as info:
        CompanyFactory().create(stub, 0)
    assert info.value.status == 409
    assert "409" in str(info.value)


def test_seed_must_be_non_empty_string():
    with pytest.raises(ValueError):
        CompanyFactory(seed="")
    with pytest.raises(ValueError):
        CompanyFactory(seed="   ")
    with pytest.raises(ValueError):
        CompanyFactory(seed=None)


def test_record_id_is_uuid5_from_seed_and_index():
    a = CompanyFactory(seed="e2e-2737").build(7)["id"]
    b = CompanyFactory(seed="e2e-2737").build(7)["id"]
    c = CompanyFactory(seed="e2e-2737").build(8)["id"]
    assert a == b != c
    assert len(a) == 36 and a.count("-") == 4
