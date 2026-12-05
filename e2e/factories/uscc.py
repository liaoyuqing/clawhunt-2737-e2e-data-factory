"""统一社会信用代码（GB 32100-2015）的生成与校验。

算法要点
--------
* 字符集 31 位：0123456789ABCDEFGHJKLMNPQRTUWXY（剔除 I、O、S、V、Z，
  避免与 1、0、5、U、2 混淆）。
* 结构：1 位登记管理部门 + 1 位机构类别 + 6 位行政区划 + 9 位组织机构代码
  + 1 位校验码，共 18 位。
* 校验位：前 17 位按固定权重加权求和，c = 31 - (sum % 31)，
  c == 31 时取 0，再查字符集得到校验字符。
* 组织机构代码自身还有一层 GB 11714 校验（8 位本体 + 1 位校验），
  这里的 org_check_char 实现它，generate_uscc 会先把这一层做对，
  因此生成的代码在 GB 32100 与 GB 11714 两层校验下都成立。
"""

from __future__ import annotations

from typing import Dict

#: GB 32100 的 31 位字符集
CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
CHAR_VALUES = dict((ch, i) for i, ch in enumerate(CHARSET))

#: 前 17 位的加权因子
WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)

#: 组织机构代码（GB 11714）字符集与权重
ORG_CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ORG_WEIGHTS = (3, 7, 9, 10, 5, 8, 4, 2)

#: 合法的登记管理部门代码：机构编制 1、民政 5、工商 9、其他 Y
REGISTER_DEPARTMENTS = frozenset("159Y")

#: 合法的机构类别代码（数字 1-9，0 不合法）
ORG_CATEGORIES = frozenset("123456789")


def check_char(body17: str) -> str:
    """按 GB 32100 计算 18 位中的第 18 位。"""
    if len(body17) != 17:
        raise ValueError("check_char 需要正好 17 位本体")
    total = 0
    for ch, weight in zip(body17, WEIGHTS):
        try:
            value = CHAR_VALUES[ch]
        except KeyError:
            raise ValueError("非法的统一社会信用代码字符: " + ch)
        total += value * weight
    remainder = total % 31
    digit = 31 - remainder
    if digit == 31:
        digit = 0
    return CHARSET[digit]


def org_check_char(body8: str) -> str:
    """按 GB 11714 计算组织机构代码的第 9 位（余数 10 记 X、11 记 0）。"""
    if len(body8) != 8:
        raise ValueError("org_check_char 需要正好 8 位本体")
    total = 0
    for ch, weight in zip(body8, ORG_WEIGHTS):
        idx = ORG_CHARSET.find(ch.upper())
        if idx < 0:
            raise ValueError("非法的组织机构代码字符: " + ch)
        total += idx * weight
    digit = 11 - total % 11
    if digit == 10:
        return "X"
    if digit == 11:
        return "0"
    return str(digit)


def is_valid_uscc(code: str, strict: bool = False) -> bool:
    """校验 18 位统一社会信用代码。

    默认只校验格式与校验位；strict=True 时额外校验登记管理部门、
    机构类别、行政区划（必须是本项目使用的 99 虚构段）与组织机构代码校验位。
    """
    if not isinstance(code, str) or len(code) != 18:
        return False
    if any(ch not in CHAR_VALUES for ch in code):
        return False
    if check_char(code[:17]) != code[17]:
        return False
    if not strict:
        return True
    if code[0] not in REGISTER_DEPARTMENTS:
        return False
    if code[1] not in ORG_CATEGORIES:
        return False
    if not code[2:8].isdigit() or not code[2:8].startswith("99"):
        return False
    return org_check_char(code[8:16]) == code[16]


def make_uscc(department: str, category: str, region_code: str, org_body8: str) -> str:
    """按部件拼出一条合法的统一社会信用代码。"""
    if department not in REGISTER_DEPARTMENTS:
        raise ValueError("登记管理部门代码必须是 1/5/9/Y 之一")
    if category not in ORG_CATEGORIES:
        raise ValueError("机构类别代码必须是数字 1-9")
    if len(region_code) != 6 or not region_code.isdigit():
        raise ValueError("行政区划代码必须是 6 位数字")
    if len(org_body8) != 8:
        raise ValueError("组织机构代码本体必须是 8 位")
    org9 = org_body8 + org_check_char(org_body8)
    body17 = department + category + region_code + org9
    return body17 + check_char(body17)


def generate_uscc(region_code: str, rnd) -> str:
    """用给定随机源生成一条合法代码（同一 rnd 状态 → 同一结果）。"""
    body8 = "".join(rnd.choice(ORG_CHARSET) for _ in range(8))
    return make_uscc("9", "1", region_code, body8)


def parse_uscc(code: str) -> Dict[str, str]:
    """拆解 18 位代码，便于在测试与日志里定位是哪一段出错。"""
    if len(code) != 18:
        raise ValueError("统一社会信用代码必须是 18 位")
    return {
        "department": code[0],
        "category": code[1],
        "region": code[2:8],
        "org_code": code[8:17],
        "check": code[17],
    }
