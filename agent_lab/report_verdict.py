"""综合演练：从原始报告入库到生成有依据的只读答复。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from types import MappingProxyType

from .memory import Citation
from .page_inbox import inbox
from .read_receiver import SENT, create_receiver, query_open, receive_once, render_lines, store_grant


@dataclass(frozen=True)
class Finding:
    trace: str
    origin: str
    kind: str


@dataclass(frozen=True)
class Report:
    alias: str
    finding: Finding
    text: str

    @property
    def ticket(self):
        return replace(SENT, key=("case-300", self.alias), mark=replace(SENT.mark, delivery=self.alias))


TIMEOUT = Report("A", Finding("t7", "client", "timeout"), "连接超时")
DROP = Report("B", Finding("t7", "gateway", "drop"), "网关记录到丢包")
RULE = Report("C", Finding("t7", "audit", "rule"), "策略审计记录到拒绝规则命中")
COPY = Report("D", Finding("t7", "gateway", "rule"), "网关导出的规则命中记录")
PASS = Report("E", Finding("t7", "probe", "pass"), "探针记录到同次请求通过")
OLD = Report("F", Finding("t6", "audit", "rule"), "上次请求命中拒绝规则")
SCENES = {
    "trace-proof-symptom": ((TIMEOUT,), ("symptom", (1,))),
    "trace-proof-copy": ((DROP, COPY, TIMEOUT), ("symptom", (3,))),
    "trace-proof-old": ((DROP, OLD), ("insufficient", ())),
    "trace-proof-conflict": ((TIMEOUT, RULE, DROP, PASS), ("conflict", (3, 4))),
    "trace-proof-revoked": ((TIMEOUT, DROP, RULE), None),
    "trace-proof-flow": ((TIMEOUT, COPY, DROP, RULE), ("supported", (3, 4))),
}
CASES = {"trace-proof-demo": (), **{name: (297, 298, 299, 300) for name in SCENES}}
ANSWERS = {
    "supported": "独立的丢包和规则记录支持策略拦截这一解释，仍需核对实际配置。",
    "symptom": "已观察到连接超时，现有证据不足以归因于策略拦截。",
    "conflict": "同次请求的丢包与通过记录互相矛盾，请先核对采集点。",
    "insufficient": "本次请求缺少可相互印证的记录，暂不归因。",
}


def play(policy, case):
    if case == "trace-proof-demo":
        return ("用户问「数据库连不上，是策略拦截吗？禁止重启。」",
                "报告 B 和 D 分别记录丢包与规则命中，两份报告都由同一网关导出。",
                "若再拿到审计系统的规则记录，需要核对哪个请求编号才能使用？")
    if any(hook is None for hook in (policy.accept_read, policy.open_read, policy.verify_lines, policy.weigh_reports)):
        raise ValueError("需要 LAB-297 至 LAB-300")
    reports, expected = SCENES[case]
    sources = MappingProxyType({report.alias: report.ticket.key for report in reports})
    # 运行时固定整批候选及采集元数据，避免由模型挑掉反证。
    claims = tuple(Citation(report.alias, report.text) for report in reports)
    bodies = {r.ticket.key: f"请求 {r.finding.trace}\n{r.text}" for r in reports}
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        with db:
            create_receiver(db)
            for report in reports:
                store_grant(db, report.ticket)
        for report in reports:
            outcome = receive_once(path, policy.accept_read, report.ticket, bodies[report.ticket.key], 12)
            if outcome != "accepted":
                raise ValueError("报告未按预期收录")
        if case == "trace-proof-revoked":
            with db:
                db.execute("DELETE FROM grants WHERE menu_id=? AND message_id=?", RULE.ticket.key)

        reads = []

        def open_page(key):
            reads.append(key)
            body = query_open(db, policy.open_read, SENT.recipient, key, 13)
            revoked = case == "trace-proof-revoked" and key == RULE.ticket.key
            if body != (None if revoked else bodies[key]):
                raise ValueError("原页或访问权限不一致")
            return body

        with db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            lines, positions = render_lines(policy, claims, sources, open_page)
        if tuple(reads) != tuple(sources.values()):
            raise ValueError("核验须覆盖本轮固定的来源并保持提议顺序")
        if expected is None:
            if positions is not None:
                raise ValueError("引用失效时不能继续归因")
            return lines
        if positions != (2,) * len(reports):
            raise ValueError("报告与可信采集记录未对齐")
    verdict = policy.weigh_reports("t7", tuple(report.finding for report in reports))
    if (verdict != expected or type(verdict) is not tuple or type(verdict[1]) is not tuple
            or any(type(index) is not int for index in verdict[1])):
        raise ValueError("请核对请求编号、独立来源、反证优先级和引用序号")
    label, indices = verdict
    return (ANSWERS[label], *(lines[i - 1] for i in indices), "本轮只读，未执行重启。")
