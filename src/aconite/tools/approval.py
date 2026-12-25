"""ACN-018 权限解决谁可以做，确认解决本次是否真的要做。"""

import json
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4

from .access import Access
from .catalog import Capability, Catalog


@dataclass(frozen=True)
class Request:
    actor: Access
    capability: Capability
    payload: str

    @classmethod
    def bind(cls, actor: Access, catalog: Catalog, name: str, args: dict):
        entry = actor.require(catalog, name)
        if not isinstance(args, dict) or not all(isinstance(k, str) for k in args):
            raise ValueError("参数必须是具名对象")
        # 冻结提交时的参数，防止确认后原字典被换成另一个目标。
        return cls(actor, entry, json.dumps(args, sort_keys=True, allow_nan=False))

    @property
    def risky(self) -> bool:
        return self.capability.sensitive or self.capability.operation != "read"


class Approvals:
    """仅限进程内。确认入口由可信 UI 调用，绝不注册为模型工具。"""

    def __init__(self):
        self._tickets = {}
        self._lock = Lock()

    def confirm(self, request: Request) -> str:
        token = uuid4().hex
        with self._lock:
            self._tickets[token] = (request, monotonic() + 60)
        return token

    def consume(self, request: Request, token: str | None) -> None:
        if not request.risky:
            return
        # 先原子取走再执行。参数不匹配和调用失败也需要重新确认，避免并发复用。
        with self._lock:
            ticket = self._tickets.pop(token, None)
        if ticket is None or ticket[0] != request or monotonic() >= ticket[1]:
            raise PermissionError("缺少匹配且未过期的确认")
