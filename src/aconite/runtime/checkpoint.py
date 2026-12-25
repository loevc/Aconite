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


# ACN-066 · 原子提交
# 写快照和记录事件必须同成同败。首版只允许插入，后续按预期版本更新，旧执行者不能覆盖已推进的任务。
def save(db: sqlite3.Connection, task: Task, event: str) -> None:
    body = dump(task)
    with db:
        if task.version == 0:
            db.execute("INSERT INTO heads VALUES(?,?,?)", (task.key, 0, body))
        else:
            changed = db.execute("UPDATE heads SET v=?,body=? WHERE k=? AND v=?",
                                 (task.version, body, task.key, task.version - 1))
            if changed.rowcount != 1:
                raise RuntimeError("快照冲突，重新读取后再决策")
        db.execute("INSERT INTO revisions VALUES(?,?,?,?)", (task.key, task.version, event, body))


# ACN-067 · 重启读取
# 使用任务键恢复。读取结束即释放事务，不要持有数据库锁等待外部模型或人工确认。
def recover(db: sqlite3.Connection, key: str) -> Task:
    with db:
        row = db.execute("SELECT body FROM heads WHERE k=?", (key,)).fetchone()
    if row is None:
        raise LookupError(key)
    return load(row[0])


# ACN-068 · 外部操作标识
# 将任务、步骤序号与动作名称共同编码。重启后复用同一标识，只有外部接收方支持去重时才可据此安全重发。
def operation_id(task: Task) -> str:
    if not task.pending:
        raise ValueError("没有待核实动作")
    return json.dumps([task.key, task.steps, task.pending], separators=(",", ":"))


# ACN-069 · 结果未知
# 查询回执只读执行，不在未知时重试写入。已确认的零用量有效，None 则保留原状态交由人工核查。
def reconcile(db: sqlite3.Connection, task: Task, lookup) -> Task:
    used = lookup(operation_id(task))
    if used is None:
        return task
    updated = settle(task, task.pending, used)
    save(db, updated, "receipt")
    return updated


# ACN-070 · 追溯版本
# 按版本读取历史以定位首次异常。这里保存每版完整快照换取简单恢复，存储成本高于差量事件，回放期间不调用工具。
def timeline(db: sqlite3.Connection, key: str) -> list[tuple[str, Task]]:
    with db:
        rows = db.execute("SELECT event,body FROM revisions WHERE k=? ORDER BY v", (key,)).fetchall()
    return [(event, load(body)) for event, body in rows]
