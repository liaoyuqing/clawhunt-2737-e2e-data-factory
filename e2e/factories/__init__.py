"""虚构测试数据工厂（S4-E2E-002）。

对外只暴露工厂类与两条落库协议；字段口径见 README。

用法：

    from e2e.factories import CompanyFactory, ContactFactory, StaffFactory
    from e2e.factories import SpaceFactory, FloorFactory, PricingFactory
    from e2e.factories import StubApiClient

    companies = CompanyFactory(seed="e2e-2737").build_many(100)   # 只生成字典
    stub = StubApiClient()
    CompanyFactory(seed="e2e-2737").create(stub, 0)              # 生成并落库
"""

from __future__ import annotations

from .api import ApiClient, ApiError, StubApiClient
from .base import DEFAULT_SEED, Factory, derive_run_id, digest_int, stable_uuid
from .companies import CompanyFactory, NAME_SUFFIX
from .contacts import CONTACT_TITLES, ContactFactory, NAME_PREFIX
from .labels import (
    INDUSTRY_LABELS,
    MEMBERSHIP_TIERS,
    PAYMENT_METHODS,
    SPACE_TYPES,
    SYNTHETIC_REGIONS,
    TERMS_MONTHS,
)
from .phone import FICTIONAL_BLOCK, FICTIONAL_PREFIX, fictional_phone, is_fictional_phone
from .pricing import PricingFactory
from .spaces import SPACE_TYPE_RULES, FloorFactory, SpaceFactory
from .staff import LOGIN_PATH, ROLE_CODES, STAFF_ROLES, StaffFactory
from .uscc import check_char, generate_uscc, is_valid_uscc, make_uscc, org_check_char, parse_uscc

__all__ = [
    "ApiClient",
    "ApiError",
    "StubApiClient",
    "Factory",
    "DEFAULT_SEED",
    "derive_run_id",
    "digest_int",
    "stable_uuid",
    "CompanyFactory",
    "ContactFactory",
    "StaffFactory",
    "SpaceFactory",
    "FloorFactory",
    "PricingFactory",
    "NAME_SUFFIX",
    "NAME_PREFIX",
    "CONTACT_TITLES",
    "STAFF_ROLES",
    "ROLE_CODES",
    "LOGIN_PATH",
    "SPACE_TYPE_RULES",
    "INDUSTRY_LABELS",
    "MEMBERSHIP_TIERS",
    "SPACE_TYPES",
    "TERMS_MONTHS",
    "PAYMENT_METHODS",
    "SYNTHETIC_REGIONS",
    "FICTIONAL_PREFIX",
    "FICTIONAL_BLOCK",
    "fictional_phone",
    "is_fictional_phone",
    "check_char",
    "org_check_char",
    "make_uscc",
    "generate_uscc",
    "is_valid_uscc",
    "parse_uscc",
]
