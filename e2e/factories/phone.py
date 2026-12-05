"""虚构手机号生成器。

真实号段一律不用，改用"可肉眼识别为工厂数据"的固定块：

    170 0000  S III

* 前 3 位 170：虚拟运营商号段，不是基础运营商的主力号段；
* 第 4-7 位固定 0000：该中段在 170 号段内没有实际放号记录，
  整批号码因此落在同一个可识别的虚构块里；
* 第 8 位 S：对象类别（1 企业 / 2 联系人 / 3 员工 / 4 楼层 / 5 房源 / 6 价格规则），
  让"这条号码属于哪类测试数据"一眼可辨；
* 第 9-11 位 III：对象内序号（000-999），保证同类对象内不重复。

由此得到 11 位号码，形如 17000001101——既满足"11 位手机号"的格式约束，
又不会与任何真实用户的号码混淆，也不会被短信/外呼系统误当成真实客户。
"""

from __future__ import annotations

FICTIONAL_PREFIX = "1700000"
FICTIONAL_BLOCK = "170-0000"

#: 对象类别位
SLOT_COMPANY = 1
SLOT_CONTACT = 2
SLOT_STAFF = 3
SLOT_FLOOR = 4
SLOT_SPACE = 5
SLOT_PRICING = 6

SLOT_NAMES = {
    SLOT_COMPANY: "会员企业",
    SLOT_CONTACT: "联系人",
    SLOT_STAFF: "员工账号",
    SLOT_FLOOR: "楼层",
    SLOT_SPACE: "房源",
    SLOT_PRICING: "价格规则",
}


def fictional_phone(slot: int, index: int) -> str:
    """生成第 slot 类对象的第 index 个虚构号码。"""
    if slot not in SLOT_NAMES:
        raise ValueError("slot 必须是 1-6，收到 " + str(slot))
    if not isinstance(index, int) or isinstance(index, bool):
        raise TypeError("index 必须是整数")
    if index < 0 or index > 999:
        raise IndexError("单个类别内序号必须在 0-999 之间，收到 " + str(index))
    return FICTIONAL_PREFIX + str(slot) + format(index, "03d")


def is_fictional_phone(value: str) -> bool:
    """判断一个号码是否落在本工厂的虚构块内。"""
    if not isinstance(value, str) or len(value) != 11:
        return False
    if not value.isdigit():
        return False
    if not value.startswith(FICTIONAL_PREFIX):
        return False
    return value[7] in "123456"


def slot_of_phone(value: str) -> int:
    """从虚构号码反推对象类别，非虚构号码抛 ValueError。"""
    if not is_fictional_phone(value):
        raise ValueError("该号码不在虚构块内: " + str(value))
    return int(value[7])
