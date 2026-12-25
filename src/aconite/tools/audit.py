"""ACN-019 在授权之前开始记录，失败和拒绝也必须有对应的结束事件。"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from .access import Access
from .approval import Approvals, Request
from .catalog import Catalog


@dataclass(frozen=True)
class Entry:
    trace: str
    at: datetime
    user: str
    task: str
    tool: str
    outcome: str


class Executor:
    """单进程课程实现。内存事件不具备持久化、防篡改或跨进程排序保证。"""

    def __init__(self, catalog: Catalog, approvals: Approvals):
        self.catalog = catalog
        self.approvals = approvals
        self.events: list[Entry] = []

    def execute(self, actor: Access, name: str, args: dict, token: str | None = None) -> str:
        trace = uuid4().hex

        def record(outcome: str) -> None:
            # 只记录已经注册的名称。用户参数、票据和处理函数返回值不进入日志。
            label = name if name in self.catalog.entries else "unknown"
            self.events.append(Entry(trace, datetime.now(UTC), actor.user, actor.task, label, outcome))

        record("requested")
        try:
            request = Request.bind(actor, self.catalog, name, args)
            self.approvals.consume(request, token)
            # 从已批准的快照恢复参数，不能再次使用调用方可修改的原字典。
            result = self.catalog.registry.call(name, json.loads(request.payload), frozenset({name}))
        except PermissionError:
            record("denied")
            raise
        except Exception:
            record("failed")
            raise
        record("succeeded")
        return result
