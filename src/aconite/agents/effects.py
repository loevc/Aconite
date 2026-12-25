"""ACN-026 内存中的模拟维护标记。回溯更换计划，补偿则产生一次新的修改。"""

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class Receipt:
    before: bool
    after: bool
    version: int


class Maintenance:
    """一次实例只管理一个模拟资源。真实系统还需按用户与资源隔离键并持久化。"""

    def __init__(self):
        self.enabled = False
        self.version = 0
        self._applied: dict[str, Receipt] = {}
        self._undone: dict[str, Receipt] = {}
        self._lock = Lock()

    def _change(self, target: bool) -> Receipt:
        self.version += 1
        receipt = Receipt(self.enabled, target, self.version)
        self.enabled = target
        return receipt

    def apply(self, key: str, enabled: bool) -> Receipt:
        """幂等重试返回最初的回执，即使操作后来被补偿，也不重新执行。"""
        if not key or type(enabled) is not bool:
            raise ValueError("需要操作键和布尔目标")
        with self._lock:
            previous = self._applied.get(key)
            if previous is not None:
                if previous.after != enabled:
                    raise ValueError("相同幂等键绑定了不同目标")
                return previous
            receipt = self._change(enabled)
            self._applied[key] = receipt
            return receipt

    def compensate(self, key: str) -> Receipt:
        """只有原操作仍是最后一次修改时才可恢复，不能覆盖其他人的后续写入。"""
        with self._lock:
            if key in self._undone:
                return self._undone[key]
            original = self._applied[key]
            if self.version != original.version:
                raise RuntimeError("版本已变化，需要人工协调")
            correction = self._change(original.before)
            self._undone[key] = correction
            return correction
