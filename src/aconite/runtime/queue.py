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


# ACN-156 · 重复投递
# 重发同一任务返回已有记录，使用同一键提交不同负载则明确报错。调用方负责确定稳定的业务键。
def enqueue(db, tenant: str, job: str, payload: str, units: int) -> None:
    if not tenant or not job or units <= 0:
        raise ValueError("缺少租户、任务或资源量")
    with db:
        db.execute("""INSERT INTO jobs(tenant,job,payload,units) VALUES(?,?,?,?)
                      ON CONFLICT(tenant,job) DO NOTHING""", (tenant, job, payload, units))
        row = db.execute("SELECT payload,units FROM jobs WHERE tenant=? AND job=?",
                         (tenant, job)).fetchone()
        if row != (payload, units):
            raise ValueError("任务键冲突")


# ACN-157 · 租户配额
# 在一条更新语句内计算活动额度并领取可容纳的任务。允许跳过大任务提高利用率，但长期满载时大任务可能饥饿。
@dataclass(frozen=True)
class Lease:
    tenant: str
    job: str
    worker: str
    epoch: int
    payload: str
    until: int


def claim(db, tenant: str, worker: str, quota: int, now: int, ttl: int) -> Lease | None:
    if not worker or min(quota, ttl) <= 0 or now < 0:
        raise ValueError("领取条件无效")
    with db:
        row = db.execute("""
            UPDATE jobs SET worker=:worker, until_ts=:expiry, epoch=epoch+1
            WHERE rowid = (
              SELECT rowid FROM jobs WHERE tenant=:tenant AND result IS NULL
                AND until_ts<=:now AND units<=:quota-(
                  SELECT COALESCE(SUM(units),0) FROM jobs
                  WHERE tenant=:tenant AND result IS NULL AND until_ts>:now
                ) ORDER BY epoch,rowid LIMIT 1
            ) RETURNING tenant,job,worker,epoch,payload,until_ts
        """, dict(tenant=tenant, worker=worker, now=now, expiry=now+ttl, quota=quota)).fetchone()
    return Lease(*row) if row else None


# ACN-158 · 心跳续期
# 租约到期后旧 Worker 即使恢复网络也不能再延期。统一由调度器提供时间，避免 Worker 各自使用有偏差的时钟。
def renew(db, lease: Lease, now: int, ttl: int) -> Lease:
    if ttl <= 0:
        raise ValueError("续期长度无效")
    with db:
        row = db.execute("""
            UPDATE jobs SET until_ts=max(until_ts,?)
            WHERE tenant=? AND job=? AND worker=? AND epoch=? AND until_ts>? AND result IS NULL
            RETURNING tenant,job,worker,epoch,payload,until_ts
        """, (now + ttl, lease.tenant, lease.job, lease.worker, lease.epoch, now)).fetchone()
        if not row:
            raise RuntimeError("执行权已失效")
    return Lease(*row)


# ACN-159 · 隔离陈旧写入
# 完成写入同时检查租户、任务、Worker、代次和有效期。代次只保护本存储，外部写入方也要识别幂等键或隔离令牌。
def finish(db, lease: Lease, now: int, result: str) -> None:
    if not isinstance(result, str):
        raise ValueError("结果必须是文本")
    with db:
        update = db.execute("""
            UPDATE jobs SET result=? WHERE tenant=? AND job=? AND worker=? AND epoch=?
              AND until_ts>? AND result IS NULL
        """, (result, lease.tenant, lease.job, lease.worker, lease.epoch, now))
        if update.rowcount != 1:
            raise RuntimeError("拒绝过期或重复完成")


# ACN-160 · 故障接管
# 首次领取允许正常开始，接管旧任务则必须先查第 10 周的检查点。需要处理结果未知的动作，不能从头无条件重跑。
def dispatch_mode(lease: Lease) -> str:
    return "start" if lease.epoch == 1 else "recover_and_reconcile"


# ACN-161 · 负载观察
# 按租户统计等待、执行、超时待接管和已完成数量。观察接口只读，不用扫描结果代替原子领取。
def snapshot(db, tenant: str, now: int) -> dict:
    with db:
        rows = db.execute("""
            SELECT CASE WHEN result IS NOT NULL THEN 'done'
                        WHEN until_ts>? THEN 'active'
                        WHEN epoch>0 THEN 'expired' ELSE 'queued' END AS state,
                   count(*) FROM jobs WHERE tenant=? GROUP BY state
        """, (now, tenant)).fetchall()
    return dict(rows)
