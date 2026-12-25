"""第 23 周 · 分布式执行的协调机制。"""

# ACN-155 · 任务队列
# 同一个任务号可在不同租户下复用。任务、租约与代次放在同一行，消费方使用独立数据库连接而非共享游标。
import sqlite3
from dataclasses import dataclass


def queue(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path, timeout=5, autocommit=False)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS jobs(
            tenant TEXT NOT NULL, job TEXT NOT NULL, payload TEXT NOT NULL,
            units INTEGER NOT NULL CHECK(units>0), worker TEXT, until_ts INTEGER DEFAULT 0,
            epoch INTEGER DEFAULT 0, result TEXT, PRIMARY KEY(tenant, job))""")
    return db
