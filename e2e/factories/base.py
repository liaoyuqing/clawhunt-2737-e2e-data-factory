"""数据工厂公共装配层。

本模块只负责与具体对象无关的三件事，字段细节由各对象模块实现：

1. seed 派生随机源：每条记录的随机种子是 sha256(seed|kind|index)，
   与调用顺序无关，因此 build_x(index) 的结果是幂等的——先造 3 家再取第 7 家，
   与直接取第 7 家得到的字节完全相同。
2. run_id 标签：默认由 seed 派生（run- + 8 位十六进制），也可显式传入，
   用于把同一次批量落库的数据打上同一个标签、便于回归后按标签清理。
3. count / overrides 的统一装配，以及 build_*（纯函数，不碰网络）与
   create_*（只经 ApiClient.post）之间的分层边界。

设计取舍：工厂不注入任何真实时钟与自增全局计数。时间戳一律由落库端生成，
否则"同一 seed 两次生成逐字节相同"这条无法成立。
"""

from __future__ import annotations

import hashlib
import random
import uuid
from typing import Any, Dict, List, Mapping, Optional

from faker import Faker

DEFAULT_SEED = "e2e-2737"
DEFAULT_LOCALE = "zh_CN"

#: uuid5 的固定命名空间：同一 seed+kind+index 永远映射到同一个 UUID，
#: 因此重复执行不会产生"看起来是新的"主键，落库端可直接按主键去重。
FACTORY_NAMESPACE = uuid.UUID("1d1f5f2a-9b3c-5e4d-8a7b-0c1d2e3f4a5b")


def digest_int(seed: str, kind: str, index: int) -> int:
    """把 (seed, kind, index) 压成一个 64 位整数，作为 random 与 Faker 的种子。"""
    raw = f"{seed}|{kind}|{index}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def derive_run_id(seed: str) -> str:
    """由 seed 派生 run_id；同一 seed 恒等，不需要额外的状态文件。"""
    return "run-" + hashlib.sha256(f"run_id|{seed}".encode("utf-8")).hexdigest()[:8]


def stable_uuid(seed: str, kind: str, index: int) -> str:
    """uuid5 主键：确定性且跨进程稳定。"""
    return str(uuid.uuid5(FACTORY_NAMESPACE, f"{seed}|{kind}|{index}"))


class Factory(object):
    """所有对象工厂的基类。

    子类只需给出 kind / endpoint 并实现 compose（可选 validate），
    build / build_many / create / create_many 由基类统一装配。
    """

    #: 对象类别，参与随机源派生与 uuid5 命名空间，子类必须覆盖
    kind = "base"
    #: 落库接口路径，子类必须覆盖
    endpoint = ""
    #: 便于日志与断言的中文名
    label = ""

    def __init__(
        self,
        seed: str = DEFAULT_SEED,
        run_id: Optional[str] = None,
        locale: str = DEFAULT_LOCALE,
        org_id: Optional[str] = None,
        site_id: Optional[str] = None,
    ) -> None:
        if not isinstance(seed, str) or not seed.strip():
            raise ValueError("seed 必须是非空字符串，例如 'e2e-2737'")
        if not isinstance(locale, str) or not locale:
            raise ValueError("locale 必须是非空字符串")
        self.seed = seed
        self.run_id = run_id or derive_run_id(seed)
        self.org_id = org_id or stable_uuid(seed, "org", 0)
        self.site_id = site_id or stable_uuid(seed, "site", 0)
        # 一个工厂实例共用一个 Faker，但在每条记录前重新 seed_instance，
        # 这样"调用顺序无关"与"Faker 初始化开销"可以兼得。
        self._faker = Faker(locale)

    # ------------------------------------------------------------------ 随机源

    def rng(self, index: int) -> random.Random:
        """第 index 条记录专用的 random 实例（独立、可复现）。"""
        return random.Random(digest_int(self.seed, self.kind + ":rng", index))

    def faker(self, index: int) -> Faker:
        """第 index 条记录专用的 Faker 视图（已按 index 重新播种）。"""
        self._faker.seed_instance(digest_int(self.seed, self.kind + ":faker", index))
        return self._faker

    def record_id(self, index: int) -> str:
        return stable_uuid(self.seed, self.kind, index)

    # ------------------------------------------------------------------ 公共字段

    def envelope(self, index: int) -> Dict[str, Any]:
        """所有对象共有、且与业务语义无关的字段。"""
        return {
            "id": self.record_id(index),
            "run_id": self.run_id,
            "org_id": self.org_id,
            "site_id": self.site_id,
        }

    # ------------------------------------------------------------------ 子类钩子

    def compose(self, index: int, rnd: random.Random, fk: Faker) -> Dict[str, Any]:
        raise NotImplementedError("子类必须实现 compose()")

    def validate(self, record: Mapping[str, Any]) -> None:
        """工厂自身对生成结果的强校验；不通过就抛 ValueError（宁可失败也不造脏数据）。"""
        return None

    # ------------------------------------------------------------------ 装配

    def build(self, index: int = 0, overrides: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        """生成一条记录的字典。纯函数：不读写网络、不读系统时钟。"""
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError("index 必须是整数")
        if index < 0:
            raise ValueError("index 必须 >= 0")
        record: Dict[str, Any] = self.envelope(index)
        record.update(self.compose(index, rnd=self.rng(index), fk=self.faker(index)))
        record.setdefault("run_id", self.run_id)
        self.validate(record)
        if overrides:
            # overrides 在校验之后生效：它是调用方的应急出口，工厂不再替它担保。
            record.update(overrides)
        return record

    def build_many(self, count: int = 1, overrides: Optional[Mapping[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(count, int) or isinstance(count, bool):
            raise TypeError("count 必须是整数")
        if count < 0:
            raise ValueError("count 必须 >= 0")
        return [self.build(i, overrides) for i in range(count)]

    def create(self, api: Any, index: int = 0, overrides: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        """生成一条记录并经 ApiClient 落库，返回"本地记录 + 服务端回执"。"""
        payload = self.build(index, overrides)
        response = api.post(self.endpoint, payload)
        merged = dict(payload)
        merged["server_id"] = response.get("id") or payload["id"]
        return merged

    def create_many(self, api: Any, count: int = 1, overrides: Optional[Mapping[str, Any]] = None) -> List[Dict[str, Any]]:
        return [self.create(api, i, overrides) for i in range(count)]

    def __repr__(self) -> str:  # pragma: no cover - 仅调试用
        return "<" + type(self).__name__ + " seed=" + self.seed + " run_id=" + self.run_id + ">"
