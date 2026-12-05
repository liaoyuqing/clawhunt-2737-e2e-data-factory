"""空间与价格规则：字段口径与"分"的整数约束。"""

import pytest

from e2e.factories import (
    FloorFactory,
    PricingFactory,
    SPACE_TYPE_RULES,
    SpaceFactory,
    fictional_phone,
    is_fictional_phone,
)


def test_three_space_types_present():
    spaces = SpaceFactory(seed="e2e-2737").build_many(30)
    kinds = set(s["space_type"] for s in spaces)
    assert kinds == {"private_office", "open_desk", "shared_space"}


def test_private_office_and_open_desk_have_workstations():
    spaces = SpaceFactory(seed="e2e-2737").build_many(30)
    for space in spaces:
        if space["space_type"] == "private_office":
            assert space["workstations"] > 0
            assert space["priced_by"] == "room"
        elif space["space_type"] == "open_desk":
            assert space["workstations"] > 0
            assert space["priced_by"] == "seat"


def test_shared_space_is_excluded_from_occupancy():
    spaces = SpaceFactory(seed="e2e-2737").build_many(30)
    shared = [s for s in spaces if s["space_type"] == "shared_space"]
    assert shared, "样本里必须有共享空间"
    for space in shared:
        assert space["counted_in_occupancy"] is False
        assert space["has_workstations"] is False
        assert space["workstations"] == 0
        assert space["unit_price_cents"] == 0
    # 出租率分母只含前两类
    counted = [s for s in spaces if s["counted_in_occupancy"]]
    assert all(s["space_type"] in ("private_office", "open_desk") for s in counted)


def test_space_validate_catches_wrong_occupancy_flag():
    factory = SpaceFactory(seed="e2e-2737")
    record = factory.build(2)  # index 2 → shared_space
    assert record["space_type"] == "shared_space"
    record["counted_in_occupancy"] = True
    with pytest.raises(ValueError):
        factory.validate(record)


def test_space_prices_are_integer_cents():
    for space in SpaceFactory(seed="e2e-2737").build_many(30):
        assert isinstance(space["unit_price_cents"], int)
        assert space["unit_price_cents"] >= 0


def test_floor_factory_bounds():
    floors = FloorFactory(seed="e2e-2737").build_many(25)
    assert all(1 <= f["floor_no"] <= 20 for f in floors)
    assert floors[0]["has_reception"] is True
    assert floors[1]["has_reception"] is False


def test_pricing_matrix_shape_is_192():
    rules = PricingFactory(seed="e2e-2737").build_many(192)
    assert len(rules) == 192
    combos = set((r["tier"], r["space_type"], r["term_months"], r["payment_method"]) for r in rules)
    assert len(combos) == 4 * 3 * 4 * 4


def test_pricing_amounts_are_non_negative_integers():
    for rule in PricingFactory(seed="e2e-2737").build_many(192):
        for field in ("base_month_cents", "month_cents", "total_cents", "deposit_cents"):
            assert isinstance(rule[field], int), field
            assert not isinstance(rule[field], bool), field
            assert rule[field] >= 0, field
        assert rule["total_cents"] == rule["month_cents"] * rule["term_months"]
        assert rule["deposit_cents"] == rule["month_cents"] * 2


def test_shared_space_pricing_is_free():
    rules = [r for r in PricingFactory(seed="e2e-2737").build_many(192) if r["space_type"] == "shared_space"]
    assert len(rules) == 64
    assert all(r["billable"] is False and r["month_cents"] == 0 for r in rules)


def test_longer_term_is_not_more_expensive_per_month():
    rules = PricingFactory(seed="e2e-2737").build_many(192)
    by_key = {}
    for rule in rules:
        by_key.setdefault((rule["tier"], rule["space_type"], rule["payment_method"]), {})[rule["term_months"]] = rule[
            "month_cents"
        ]
    for key, months in by_key.items():
        if not months.get(1):
            continue
        assert months[12] <= months[6] <= months[3] <= months[1], key


def test_fictional_phone_block():
    assert fictional_phone(2, 7) == "17000002007"
    assert is_fictional_phone("17000002007") is True
    assert is_fictional_phone("13800138000") is False
    assert is_fictional_phone("1700000200") is False
    with pytest.raises(ValueError):
        fictional_phone(9, 0)
    with pytest.raises(IndexError):
        fictional_phone(1, 1000)


def test_all_phones_come_from_the_fictional_block():
    records = (
        SpaceFactory().build_many(10) + FloorFactory().build_many(5) + PricingFactory().build_many(10)
    )
    assert all(is_fictional_phone(r["phone"]) for r in records)
