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


# ACN-065 · 检查点仓库
# 每个任务有一份最新快照和按版本排列的记录。调用者管理连接生命周期，写入使用独立的非自动提交连接。
def open_store(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path, timeout=5, autocommit=False)
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS heads(k TEXT PRIMARY KEY, v INTEGER, body TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS revisions(
            k TEXT, v INTEGER, event TEXT, body TEXT, PRIMARY KEY(k,v))""")
    return db
