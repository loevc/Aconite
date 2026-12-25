"""第 10 周 · 持久化执行。"""

# ACN-064 · 状态编码
# 为落盘格式单独编号。旧版本字段含义改变时需要迁移，不能把代码版本、状态版本和序列化格式混用。
from dataclasses import asdict
import json
import sqlite3

from .state import Task, Phase, settle


def dump(task: Task) -> str:
    return json.dumps({"schema": 1, "task": asdict(task)}, ensure_ascii=False)


def load(raw: str) -> Task:
    data = json.loads(raw)
    if data["schema"] != 1:
        raise ValueError("不支持的快照格式")
    fields = data["task"]
    fields["phase"] = Phase(fields["phase"])
    return Task(**fields)
