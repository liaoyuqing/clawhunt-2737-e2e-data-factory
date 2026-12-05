"""AC3：企业名以「（虚构）」结尾、联系人姓名以「测试」开头。"""

import pytest

from e2e.factories import CONTACT_TITLES, NAME_PREFIX, NAME_SUFFIX, CompanyFactory, ContactFactory


def test_ac3_every_company_name_ends_with_fictional_marker():
    companies = CompanyFactory(seed="e2e-2737").build_many(100)
    assert all(c["name"].endswith(NAME_SUFFIX) for c in companies)
    assert len(companies) == 100


def test_ac3_every_contact_name_starts_with_test_prefix():
    contacts = ContactFactory(seed="e2e-2737").build_many(100)
    assert all(c["name"].startswith(NAME_PREFIX) for c in contacts)
    assert len(contacts) == 100


def test_company_names_are_unique_and_follow_template():
    companies = CompanyFactory(seed="e2e-2737").build_many(100)
    names = [c["name"] for c in companies]
    assert len(set(names)) == 100
    for name in names:
        assert name.startswith("示例")
        assert name.endswith("有限公司" + NAME_SUFFIX)
        # 行业段不重复堆叠（例如不能出现"科技科技有限公司"）
        assert "科技科技" not in name


def test_contact_names_follow_template():
    contacts = ContactFactory(seed="e2e-2737").build_many(60)
    for contact in contacts:
        name = contact["name"]
        assert name.startswith(NAME_PREFIX)
        # 「测试甲 01」：前缀 + 一个天干 + 空格 + 两位序号
        assert len(name) == len(NAME_PREFIX) + 1 + 1 + 2


def test_company_industry_comes_from_label_dictionary():
    from e2e.factories import INDUSTRY_LABELS

    codes = set(row[0] for row in INDUSTRY_LABELS)
    companies = CompanyFactory(seed="e2e-2737").build_many(100)
    assert all(c["industry_code"] in codes for c in companies)
    assert all(len(c["industry_tags"]) >= 1 for c in companies)


def test_contact_title_and_decision_flag():
    allowed = set(row[0] for row in CONTACT_TITLES)
    contacts = ContactFactory(seed="e2e-2737").build_many(24)
    assert all(c["title_code"] in allowed for c in contacts)
    assert all(isinstance(c["is_decision_maker"], bool) for c in contacts)
    # 决策人只能出现在总经理/财务负责人这两类职务上
    decision_titles = set(row[0] for row in CONTACT_TITLES if row[2])
    assert set(c["title_code"] for c in contacts if c["is_decision_maker"]) <= decision_titles


def test_factory_validate_rejects_bad_names():
    company = CompanyFactory(seed="e2e-2737")
    record = company.build(0)
    record["name"] = "示例甲公司"
    with pytest.raises(ValueError):
        company.validate(record)

    contact = ContactFactory(seed="e2e-2737")
    record = contact.build(0)
    record["name"] = "张三"
    with pytest.raises(ValueError):
        contact.validate(record)
