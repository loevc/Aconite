"""ACN-017 将授权绑定到工具、资源、操作三元组，避免独立集合产生权限交叉。"""

from dataclasses import dataclass

from .catalog import Capability, Catalog


@dataclass(frozen=True)
class Grant:
    name: str
    resource: str
    operation: str


@dataclass(frozen=True)
class Access:
    """由可信应用根据登录身份和任务创建，模型输入中不接受这四个字段。"""

    user: str
    task: str
    grants: frozenset[Grant]
    scope: frozenset[Grant]

    def permits(self, entry: Capability) -> bool:
        required = Grant(entry.tool.name, entry.resource, entry.operation)
        return bool(self.user and self.task and required in self.grants and required in self.scope)

    def visible(self, catalog: Catalog) -> frozenset[str]:
        return frozenset(name for name, entry in catalog.entries.items() if self.permits(entry))

    def require(self, catalog: Catalog, name: str) -> Capability:
        # 入口统一拒绝，避免通过错误区分“工具不存在”和“工具无权访问”。
        entry = catalog.entries.get(name)
        if entry is None or not self.permits(entry):
            raise PermissionError("任务不允许此操作")
        return entry
