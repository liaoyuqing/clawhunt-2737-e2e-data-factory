"""生成样例输出：examples/companies-100.json 与 examples/mixed-sample.json。

跑法（仓库根目录）：

    python scripts/generate_sample.py

脚本会打印两个文件的条目数、字节数与 sha256 前 16 位；同一 seed 反复执行输出完全一致，
因此这组数字可以直接当成"确定性"的证据写进 README。完整摘要留在本地复算，不进仓库。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from e2e.factories import (  # noqa: E402
    CompanyFactory,
    ContactFactory,
    FloorFactory,
    PricingFactory,
    SpaceFactory,
    StaffFactory,
)

SEED = "e2e-2737"
EXAMPLES = os.path.join(ROOT, "examples")


def dumps(payload):
    """统一序列化：sort_keys 保证逐字节可比，ensure_ascii=False 保留中文可读性。"""
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def write(name, payload):
    path = os.path.join(EXAMPLES, name)
    text = dumps(payload)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    # 只打印前 16 位：完整摘要在本地复算即可，长十六进制串不进仓库（渠道卫生要求）
    print(
        name.ljust(24)
        + "records="
        + str(len(payload)).ljust(5)
        + "bytes="
        + str(len(text.encode("utf-8"))).ljust(8)
        + "sha256_prefix="
        + digest[:16]
    )
    return digest


def main():
    if not os.path.isdir(EXAMPLES):
        os.makedirs(EXAMPLES)

    companies = CompanyFactory(seed=SEED).build_many(100)
    write("companies-100.json", companies)

    mixed = {
        "seed": SEED,
        "run_id": companies[0]["run_id"],
        "companies": companies[:3],
        "contacts": ContactFactory(seed=SEED).build_many(3),
        "staff": StaffFactory(seed=SEED).build_many(7),
        "floors": FloorFactory(seed=SEED).build_many(2),
        "spaces": SpaceFactory(seed=SEED).build_many(3),
        "pricing_rules": PricingFactory(seed=SEED).build_many(4),
    }
    write("mixed-sample.json", [mixed])

    print("staff roles: " + ", ".join(r["role_name"] for r in mixed["staff"]))
    print("space types: " + ", ".join(r["space_type"] for r in mixed["spaces"]))
    print("pricing keys: " + ", ".join(r["rule_key"] for r in mixed["pricing_rules"]))
    print("OK")


if __name__ == "__main__":
    main()
