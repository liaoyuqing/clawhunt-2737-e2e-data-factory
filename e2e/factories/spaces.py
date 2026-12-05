"""楼层与房源工厂。

三类空间对应三种运营口径：

* 独立办公室（private_office）：带工位数，按间计价，计入出租率；
* 开放工位区（open_desk）：带工位数，按工位计价，计入出租率；
* 共享空间（shared_space）：会议室/洽谈区/茶水间这类配套设施，不计工位费，
  counted_in_occupancy=False——需求里"共享空间标记为不计出租率"就是这一条。

出租率的分母因此只统计 counted_in_occupancy=True 的房源，
共享空间无论怎么造都不会把出租率算歪。
"""

from __future__ import annotations

import random
from typing import Any, Dict, Mapping

from faker import Faker

from .base import Factory
from .labels import SPACE_TYPES
from .phone import SLOT_FLOOR, SLOT_SPACE, fictional_phone

#: 空间类型 → (中文名, 是否带工位, 是否计出租率)
SPACE_TYPE_RULES = {
    "private_office": ("独立办公室", True, True),
    "open_desk": ("开放工位区", True, True),
    "shared_space": ("共享空间", False, False),
}


class FloorFactory(Factory):
    """楼层：一栋楼的第 N 层，房源挂在楼层下。"""

    kind = "floor"
    endpoint = "/space/floors"
    label = "楼层"

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        floor_no = index % 20 + 1
        return {
            "floor_no": floor_no,
            "name": str(floor_no).rjust(2, "0") + " 层",
            "building": "示例中心 A 座",
            "area_sqm": 800 + (index % 6) * 120,
            "usable_area_sqm": 640 + (index % 6) * 96,
            "has_reception": floor_no == 1,
            "phone": fictional_phone(SLOT_FLOOR, index % 1000),
            "status": "active",
        }

    def validate(self, record: Mapping[str, Any]) -> None:
        if not 1 <= int(record.get("floor_no", 0)) <= 20:
            raise ValueError("楼层号必须在 1-20 之间")


class SpaceFactory(Factory):
    """房源。"""

    kind = "space"
    endpoint = "/space/spaces"
    label = "房源"

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        type_code = SPACE_TYPES[index % len(SPACE_TYPES)][0]
        type_name, has_workstations, counted = SPACE_TYPE_RULES[type_code]
        floor_no = index % 20 + 1
        code = "A" + str(floor_no).rjust(2, "0") + "-" + str(index % 99 + 1).rjust(3, "0")

        if type_code == "private_office":
            workstations = 4 + (index % 5) * 2          # 4/6/8/10/12 工位
            unit_price_cents = (12000 + (index % 10) * 1500) * 100
            priced_by = "room"
        elif type_code == "open_desk":
            workstations = 20 + (index % 4) * 10        # 20/30/40/50 工位
            unit_price_cents = (1800 + (index % 8) * 100) * 100
            priced_by = "seat"
        else:
            workstations = 0
            unit_price_cents = 0
            priced_by = "included"

        return {
            "code": code,
            "name": code + " " + type_name,
            "space_type": type_code,
            "space_type_name": type_name,
            "floor_no": floor_no,
            "area_sqm": 18 + (index % 12) * 6,
            "workstations": workstations,
            # 共享空间的工位数为 0 且不计出租率：这条是需求里的硬口径
            "has_workstations": has_workstations,
            "counted_in_occupancy": counted,
            "priced_by": priced_by,
            "unit_price_cents": unit_price_cents,
            "phone": fictional_phone(SLOT_SPACE, index % 1000),
            "status": "vacant" if index % 5 else "occupied",
        }

    def validate(self, record: Mapping[str, Any]) -> None:
        type_code = record.get("space_type")
        if type_code not in SPACE_TYPE_RULES:
            raise ValueError("空间类型必须是三类之一: " + str(type_code))
        _, has_ws, counted = SPACE_TYPE_RULES[type_code]
        if bool(record.get("has_workstations")) != has_ws:
            raise ValueError("has_workstations 与空间类型不一致: " + str(type_code))
        if bool(record.get("counted_in_occupancy")) != counted:
            raise ValueError("counted_in_occupancy 与空间类型不一致: " + str(type_code))
        ws = record.get("workstations")
        if not isinstance(ws, int) or isinstance(ws, bool) or ws < 0:
            raise ValueError("workstations 必须是非负整数")
        if has_ws and ws <= 0:
            raise ValueError("带工位的空间 workstations 必须 > 0")
        if not has_ws and ws != 0:
            raise ValueError("共享空间的 workstations 必须为 0")
        price = record.get("unit_price_cents")
        if not isinstance(price, int) or isinstance(price, bool) or price < 0:
            raise ValueError("价格必须以「分」存为整数")
