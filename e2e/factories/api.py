"""落库通道：ApiClient 协议与本仓库自带的 StubApiClient。

真实环境下 create_* 只认一个鸭子类型对象：它有 post(path, payload) -> dict。
这里不绑定任何 HTTP 库（requests / httpx 都不引入），因此本包无第三方运行时依赖
（除 Faker 用于 zh_CN 姓名与地址语料）。

对接点见 README 的「对接点」一节：把 ApiClient 换成指向 S2-CRM / S2-IAM / S2-SPACE
的真实实现即可，工厂代码一行都不用改。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

try:  # Python 3.8+
    from typing import Protocol, runtime_checkable
except ImportError:  # pragma: no cover
    Protocol = object  # type: ignore
    runtime_checkable = lambda x: x  # type: ignore


@runtime_checkable
class ApiClient(Protocol):
    """工厂唯一依赖的落库协议。"""

    def post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        ...


class ApiError(RuntimeError):
    """服务端返回非 2xx 或响应体缺字段时抛出，工厂不做静默重试。"""

    def __init__(self, path: str, status: int, body: str) -> None:
        self.path = path
        self.status = status
        self.body = body
        super(ApiError, self).__init__(
            "POST " + path + " 失败，status=" + str(status) + "，body=" + body[:200]
        )


class StubApiClient(object):
    """内存接口桩：记录每一次调用，并按对象端点回一份带 id 的回执。

    用途有三个：
    1. 单元测试断言"create 走了哪个端点、带了多少条、payload 长什么样"；
    2. 在没有客户测试环境时验证登录链路（POST /auth/login 返回 token）；
    3. 作为真实 ApiClient 的行为契约参考。
    """

    #: 这些端点的回执会额外带一个 token 字段，模拟登录成功
    TOKEN_ENDPOINTS = ("/auth/login",)

    def __init__(self, fail_on: Optional[Tuple[str, int]] = None) -> None:
        #: (path, payload, response) 三元组，按调用顺序追加
        self.calls: List[Tuple[str, Dict[str, Any], Dict[str, Any]]] = []
        #: fail_on 形如 ("/crm/companies", 409)，用于测试失败语义
        self.fail_on = fail_on
        self._seq = 0

    # ------------------------------------------------------------------ 协议

    def post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(path, str) or not path.startswith("/"):
            raise ValueError("path 必须以 / 开头，收到 " + repr(path))
        if not isinstance(payload, dict):
            raise TypeError("payload 必须是 dict")
        if self.fail_on and self.fail_on[0] == path:
            raise ApiError(path, self.fail_on[1], "stub 主动失败")
        self._seq += 1
        response: Dict[str, Any] = {
            "id": payload.get("id") or "stub-" + str(self._seq).rjust(6, "0"),
            "ok": True,
        }
        if path in self.TOKEN_ENDPOINTS:
            response["token"] = "stub-token-" + str(self._seq).rjust(6, "0")
            response["expires_in"] = 7200
        self.calls.append((path, payload, response))
        return response

    # ------------------------------------------------------------------ 断言辅助

    def calls_to(self, path: str) -> List[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
        """只取某个端点的调用，测试里读起来更短。"""
        return [c for c in self.calls if c[0] == path]

    def payloads(self, path: str) -> List[Dict[str, Any]]:
        return [c[1] for c in self.calls_to(path)]

    def count(self) -> int:
        return len(self.calls)

    def paths(self) -> List[str]:
        return [c[0] for c in self.calls]

    def reset(self) -> None:
        self.calls = []
        self._seq = 0
