"""AC2：统一社会信用代码 100% 通过校验位检查。"""

import pytest

from e2e.factories import (
    CompanyFactory,
    check_char,
    is_valid_uscc,
    make_uscc,
    org_check_char,
    parse_uscc,
)
from e2e.factories.uscc import CHARSET, WEIGHTS

# 三个手工构造的样例：两条合法、一条非法
# 合法样例 1：工商登记（9）、企业（1）、99 虚构段、组织机构代码 99101001 + 校验位
VALID_SAMPLE_1 = make_uscc("9", "1", "990101", "99101001")
# 合法样例 2：机构编制（1）、事业单位（2）、不同行政区划
VALID_SAMPLE_2 = make_uscc("1", "2", "990401", "99101002")
# 非法样例：与合法样例 1 只差最后一位，校验位必然不再成立
INVALID_SAMPLE = VALID_SAMPLE_1[:17] + ("0" if VALID_SAMPLE_1[17] != "0" else "1")


def test_handmade_valid_samples_pass():
    assert len(VALID_SAMPLE_1) == 18
    assert len(VALID_SAMPLE_2) == 18
    assert is_valid_uscc(VALID_SAMPLE_1)
    assert is_valid_uscc(VALID_SAMPLE_2)


def test_handmade_invalid_sample_fails():
    assert INVALID_SAMPLE[:17] == VALID_SAMPLE_1[:17]
    assert is_valid_uscc(INVALID_SAMPLE) is False


def test_ac2_all_generated_uscc_pass_check_digit():
    factory = CompanyFactory(seed="e2e-2737")
    companies = factory.build_many(100)
    codes = [c["uscc"] for c in companies]
    assert len(codes) == 100
    assert len(set(codes)) == 100, "100 家企业的信用代码不能重复"
    for code in codes:
        assert len(code) == 18
        assert all(ch in CHARSET for ch in code)
        assert check_char(code[:17]) == code[17]
        assert is_valid_uscc(code, strict=True)


def test_ac2_check_digit_matches_weighted_sum_definition():
    """不依赖被测函数，直接按 GB 32100 的定义复算一遍。"""
    body = VALID_SAMPLE_1[:17]
    total = sum(CHARSET.index(ch) * w for ch, w in zip(body, WEIGHTS))
    expected = (31 - total % 31) % 31
    assert CHARSET.index(VALID_SAMPLE_1[17]) == expected


def test_org_code_layer_also_valid():
    """组织机构代码的 GB 11714 校验位也成立（strict 模式的第二层）。"""
    code = parse_uscc(VALID_SAMPLE_1)
    assert org_check_char(code["org_code"][:8]) == code["org_code"][8]


@pytest.mark.parametrize(
    "broken",
    [
        "",
        "12345",
        "9199010199101001",          # 16 位
        "919901019910100141",        # 19 位
        "9199010199101001IW",        # 含 I/W 之外的非法字符 I
        "9199010199101001O0",        # 含非法字符 O
    ],
)
def test_malformed_codes_are_rejected(broken):
    assert is_valid_uscc(broken) is False


def test_strict_mode_rejects_real_region_codes():
    """strict 模式只接受 99 虚构行政区划，防止有人拿真实区划代码混进来。"""
    real = make_uscc("9", "1", "110101", "99101001")
    assert is_valid_uscc(real) is True        # 校验位本身是合法的
    assert is_valid_uscc(real, strict=False) is True
    assert is_valid_uscc(real, strict=True) is False


def test_factory_refuses_to_emit_invalid_uscc():
    """验证 validate 真的在拦：把校验位改掉后 validate 必须抛错。"""
    factory = CompanyFactory(seed="e2e-2737")
    record = factory.build(0)
    factory.validate(record)  # 原始记录应当通过
    record["uscc"] = record["uscc"][:17] + ("0" if record["uscc"][17] != "0" else "1")
    with pytest.raises(ValueError):
        factory.validate(record)
