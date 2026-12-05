"""AC1：同一 seed 连续两次生成 100 家企业，输出 JSON 的 diff 为空。"""

import json

import pytest

from e2e.factories import CompanyFactory, ContactFactory, derive_run_id, PricingFactory, SpaceFactory


def dump(records):
    """统一序列化口径：sort_keys + ensure_ascii=False，逐字节比对。"""
    return json.dumps(records, sort_keys=True, ensure_ascii=False)


def test_ac1_two_runs_of_100_companies_are_byte_identical():
    first = CompanyFactory(seed="e2e-2737").build_many(100)
    second = CompanyFactory(seed="e2e-2737").build_many(100)
    assert len(first) == 100
    assert dump(first) == dump(second)
    # 用集合索引逐条比对，定位能力比字符串 diff 强
    for a, b in zip(first, second):
        assert a == b


def test_ac1_repeated_calls_on_one_instance_are_stable():
    factory = CompanyFactory(seed="e2e-2737")
    assert dump(factory.build_many(100)) == dump(factory.build_many(100))


def test_index_is_order_independent():
    """先造 3 条再取第 41 条，与直接取第 41 条应完全一致。"""
    factory = CompanyFactory(seed="e2e-2737")
    factory.build_many(3)
    lazy = factory.build(41)
    eager = CompanyFactory(seed="e2e-2737").build(41)
    assert lazy == eager


def test_different_seeds_differ():
    a = CompanyFactory(seed="seed-a").build_many(100)
    b = CompanyFactory(seed="seed-b").build_many(100)
    assert dump(a) != dump(b)
    # 名字由 index 决定（不走随机），所以变了的是主键与 run_id
    assert [r["id"] for r in a] != [r["id"] for r in b]
    assert [r["run_id"] for r in a] != [r["run_id"] for r in b]


def test_run_id_is_derived_from_seed():
    assert derive_run_id("e2e-2737") == derive_run_id("e2e-2737")
    assert derive_run_id("e2e-2737") != derive_run_id("e2e-2738")
    assert CompanyFactory(seed="e2e-2737").build(0)["run_id"] == derive_run_id("e2e-2737")


def test_explicit_run_id_overrides_derived_one():
    factory = CompanyFactory(seed="e2e-2737", run_id="run-manual-0001")
    assert all(r["run_id"] == "run-manual-0001" for r in factory.build_many(10))


def test_all_objects_share_one_run_id():
    seed = "e2e-2737"
    run_ids = set()
    for factory in (
        CompanyFactory(seed=seed),
        ContactFactory(seed=seed),
        SpaceFactory(seed=seed),
        PricingFactory(seed=seed),
    ):
        run_ids.update(r["run_id"] for r in factory.build_many(5))
    assert len(run_ids) == 1


def test_ids_are_unique_within_a_batch():
    for factory, count in (
        (CompanyFactory(), 100),
        (ContactFactory(), 100),
        (SpaceFactory(), 60),
        (PricingFactory(), 192),
    ):
        ids = [r["id"] for r in factory.build_many(count)]
        assert len(set(ids)) == count


def test_pricing_matrix_is_complete_and_deterministic():
    factory = PricingFactory(seed="e2e-2737")
    rules = factory.build_many(192)
    keys = [r["rule_key"] for r in rules]
    assert len(set(keys)) == 192
    assert dump(rules) == dump(PricingFactory(seed="e2e-2737").build_many(192))
