"""从已确认的偏好生成本轮格式配置，不修改长期记忆。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace

from .memory_forget import LIN, Owner
from .runtime import Policies


@dataclass(frozen=True)
class Context:
    owner: Owner
    session: str
    turn: int


@dataclass(frozen=True)
class Rule:
    owner: Owner
    slot: str
    value: str | None
    session: str | None = None
    turn: int | None = None


@dataclass(frozen=True)
class Choice:
    value: str
    origin: str


DEFAULTS = {"language": "中文", "style": "段落"}
RULES = (
    Rule(LIN, "style", "短段落", "db", 3),
    Rule(LIN, "language", None, "db", 3),
    Rule(LIN, "style", "列表", "db"),
    Rule(LIN, "style", "表格"),
    Rule(LIN, "language", "英文"),
)
CONTEXTS = {
    "pref-once": Context(LIN, "db", 3),
    "pref-next": Context(LIN, "db", 4),
    "pref-elsewhere": Context(LIN, "web", 3),
    "pref-neighbor": Context(Owner("lab", "lin"), "db", 3),
}
CASES = {key: (261,) for key in CONTEXTS}
CASES["pref-demo"] = ()


@dataclass(frozen=True)
class Edit:
    slot: str
    action: str
    value: str | None = None


FORMATS = {"language": ("中文", "英文"), "style": ("段落", "短段落", "表格", "列表")}
EDITS = {
    "pref-reset": ("pref-next", (Edit("style", "reset"),)),
    "pref-inherit": ("pref-next", (Edit("style", "inherit"),)),
    "pref-shadow": ("pref-once", (Edit("style", "inherit"),)),
    "pref-batch": ("pref-next", (Edit("language", "set", "中文"), Edit("style", "reset"))),
    "pref-invalid": ("pref-next", (Edit("language", "reset"), Edit("style", "set", "未知"))),
}
CASES.update({name: (261, 262) for name in EDITS})
CASES["pref-edit-demo"] = ()


@dataclass(frozen=True)
class Impact:
    slot: str
    current: str
    following: str


IMPACTS = {
    "pref-impact-now": EDITS["pref-inherit"],
    "pref-impact-later": EDITS["pref-shadow"],
    "pref-impact-origin": ("pref-next", (Edit("language", "set", "英文"),)),
    "pref-impact-same": ("pref-next", (Edit("style", "set", "列表"),)),
    "pref-impact-batch": ("pref-once", (Edit("style", "reset"), Edit("language", "set", "英文"))),
}
CASES.update({name: (261, 262, 263) for name in IMPACTS})
CASES["pref-impact-demo"] = ()


@dataclass(frozen=True)
class Undo:
    edits: tuple[Edit, ...]
    conflicts: tuple[str, ...]


UNDO_CURRENT = {
    "pref-undo-clean": {"style": None, "language": "中文"},
    "pref-undo-conflict": {"style": "表格", "language": "中文"},
    "pref-undo-repeat": {"style": "列表"},
}
CASES.update({name: (264,) for name in UNDO_CURRENT})
CASES["pref-undo-demo"] = ()


BASE_HISTORY = ({"style": "列表"}, {"style": None, "language": "中文"})
HISTORIES = {
    "pref-version-base": BASE_HISTORY,
    "pref-version-aba": BASE_HISTORY + ({"style": "表格", "language": "中文"}, BASE_HISTORY[-1]),
    "pref-version-delete": BASE_HISTORY + ({"style": None}, {"style": None}),
}
CASES.update({name: (265,) for name in HISTORIES})
CASES["pref-version-demo"] = ()

GUARDED = {
    "pref-guard-clean": BASE_HISTORY,
    "pref-guard-aba": HISTORIES["pref-version-aba"],
    "pref-guard-restored": HISTORIES["pref-version-delete"],
    "pref-guard-conflict": BASE_HISTORY + (UNDO_CURRENT["pref-undo-conflict"],),
}
CASES.update({name: (264, 265, 266) for name in GUARDED})
CASES["pref-guard-demo"] = ()

CASES["pref-commit-demo"] = ()
COMMIT_CASES = ("pref-commit-clean", "pref-commit-race", "pref-commit-aba", "pref-commit-retry")
CASES.update({name: (267,) for name in COMMIT_CASES})


@dataclass(frozen=True)
class UndoReceipt:
    request: str
    plan: str
    status: str


RECEIPTS = {
    "pref-receipt-lost": (),
    "pref-receipt-stale": (UndoReceipt("u1", "p1", "stale"),),
    "pref-receipt-found": (UndoReceipt("u1", "p1", "committed"),),
    "pref-receipt-other": (UndoReceipt("u2", "p1", "committed"),),
    "pref-receipt-reused": (UndoReceipt("u1", "p2", "committed"),),
    "pref-receipt-late": (UndoReceipt("u1", "p1", "committed"), UndoReceipt("u1", "p1", "stale")),
}
CASES.update({name: (268,) for name in RECEIPTS})
CASES["pref-receipt-demo"] = ()


def report_undo(policy, receipts):
    if policy.undo_outcome is None:
        raise ValueError("需要 LAB-268")
    outcome = policy.undo_outcome("u1", "p1", receipts)
    messages = {
        "confirmed": "已确认该请求曾成功撤销，当前设置可能已有后续变化。",
        "stale": "已记录的尝试因版本冲突未写入，请重新预览。",
        "unknown": "尚未确认撤销结果，先查询原请求。",
        "mismatch": "同一请求号关联了其他计划，暂停并核对。",
    }
    if not isinstance(outcome, str) or outcome not in messages:
        raise ValueError("未知撤销结果")
    return (messages[outcome],)


def session_store():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE preference(
        slot TEXT PRIMARY KEY, action TEXT NOT NULL, value TEXT, version INTEGER NOT NULL,
        CHECK ((action = 'set' AND value IS NOT NULL) OR
               (action IN ('reset', 'inherit') AND value IS NULL)))""")
    db.executemany("INSERT INTO preference VALUES (?, ?, ?, ?)",
                   (("language", "set", "中文", 1), ("style", "reset", None, 1)))
    db.commit()
    return db


def stored(db):
    return tuple(db.execute("SELECT slot, action, value, version FROM preference ORDER BY slot"))


CASES.update({"pref-savepoint-demo": (), "pref-savepoint-ok": (269,), "pref-savepoint-race": (269,),
              "pref-savepoint-lost": (268, 269), "pref-savepoint-stale": (268, 269)})


def receipt_store():
    db = session_store()
    db.execute("""CREATE TABLE receipt(request TEXT NOT NULL, plan TEXT NOT NULL,
                  status TEXT NOT NULL CHECK(status IN ('committed', 'stale')))""")
    return db


def read_receipts(db):
    return tuple(UndoReceipt(*row) for row in db.execute("SELECT request, plan, status FROM receipt ORDER BY rowid"))


def savepoint_scene(policy, case):
    if case == "pref-savepoint-demo":
        return ("外层事务已开始。第一行语言写入成功，第二行格式版本过期。",
                "需要撤回语言写入，同时保留本次冲突回执。如果此时回执也写失败，哪些数据可以提交？")
    if policy.record_undo is None:
        raise ValueError("需要 LAB-269")
    race = case in ("pref-savepoint-race", "pref-savepoint-stale")
    with closing(receipt_store()) as db:
        if race:
            db.execute("UPDATE preference SET value='表格', action='set', version=2 WHERE slot='style'")
            db.commit()
        before = stored(db)
        calls = []

        def apply():
            calls.append(1)
            db.execute("UPDATE preference SET action='inherit', value=NULL, version=3 WHERE slot='language'")
            return db.execute("""UPDATE preference SET action='set', value='列表', version=3
                                 WHERE slot='style' AND version=1""").rowcount == 1

        with db:
            db.execute("BEGIN")
            policy.record_undo(db, "u1", "p1", apply)
            if not db.in_transaction or len(calls) != 1:
                raise ValueError("须在外层事务内执行一次写入并保留事务")
            expected = before if race else (("language", "inherit", None, 3), ("style", "set", "列表", 3))
            if stored(db) != expected or read_receipts(db) != (UndoReceipt("u1", "p1", "stale" if race else "committed"),):
                raise ValueError("偏好状态与回执不一致")
        receipts = read_receipts(db)
        if case in ("pref-savepoint-lost", "pref-savepoint-stale"):
            return report_undo(policy, receipts)
        return (f"提交后回执={receipts[0].status}", f"语言操作={stored(db)[0][1]}")


def commit_preview(policy, case):
    with closing(session_store()) as db:
        edits = (Edit("language", "inherit"), Edit("style", "set", "列表"))
        version = 2
        if case in ("pref-commit-race", "pref-commit-aba", "pref-commit-demo"):
            db.execute("UPDATE preference SET action='set', value='表格', version=2 WHERE slot='style'")
            version = 3
            if case == "pref-commit-aba":
                db.execute("UPDATE preference SET action='reset', value=NULL, version=3 WHERE slot='style'")
                version = 4
            db.commit()
        if case == "pref-commit-demo":
            return ("预览时语言与格式均为第 1 版，计划依次恢复继承语言和列表格式。",
                    f"提交前数据库已有 {stored(db)[1]}。如果第二项写入失败，第一项应该怎样处理？")
        if policy.commit_undo is None:
            raise ValueError("需要 LAB-267")
        trace = []
        for attempt in range(2 if case == "pref-commit-retry" else 1):
            before = stored(db)
            ok = policy.commit_undo(db, edits, {"language": 1, "style": 1}, version + attempt)
            if type(ok) is not bool or db.in_transaction:
                raise ValueError("需要返回布尔值并结束事务")
            after = stored(db)
            if not ok and before != after:
                raise ValueError("冲突后仍有部分写入")
            if not ok and all(row[3] == 1 for row in before):
                raise ValueError("版本仍然匹配，误报冲突")
            if ok and (any(row[3] != 1 for row in before) or after != tuple(
                    (e.slot, e.action, e.value, version + attempt) for e in edits)):
                raise ValueError("覆盖了后续修改或未完整提交")
            trace.append("已提交" if ok else "版本冲突，整批未写入")
        return (*trace, *(f"{s}={a} {v or 'NULL'} v{n}" for s, a, v, n in stored(db)))


def versions(policy, history):
    if policy.preference_versions is None:
        raise ValueError("需要 LAB-265")
    result = policy.preference_versions(tuple(FORMATS), tuple(row.copy() for row in history))
    if not isinstance(result, dict) or set(result) != set(FORMATS):
        raise ValueError("版本字段不完整或越界")
    if any(type(v) is not int or not 0 <= v < len(history) for v in result.values()):
        raise ValueError("版本超出历史范围")
    return result


def preview_undo(policy, current, history=None):
    if policy.preference_undo is None:
        raise ValueError("需要 LAB-264")
    slots = ("language", "style")
    plan = policy.preference_undo(slots, BASE_HISTORY[0].copy(), BASE_HISTORY[1].copy(), current.copy())
    if not isinstance(plan, Undo) or not isinstance(plan.edits, tuple) or not isinstance(plan.conflicts, tuple):
        raise ValueError("撤销计划格式错误")
    if plan.conflicts and plan.edits:
        raise ValueError("存在冲突时不可部分撤销")
    for edit in plan.edits:
        if not isinstance(edit, Edit) or edit.slot not in slots:
            raise ValueError("撤销字段越界")
        if edit.action == "set":
            if edit.value not in FORMATS[edit.slot]:
                raise ValueError("撤销值无效")
        elif edit.action not in ("reset", "inherit") or edit.value is not None:
            raise ValueError("撤销操作无效")
    targets = plan.conflicts or tuple(e.slot for e in plan.edits)
    if targets != tuple(s for s in slots if s in targets):
        raise ValueError("撤销字段越界、重复或乱序")
    if plan.conflicts:
        return ("整批暂停，冲突字段：" + "、".join(plan.conflicts),)
    if history is not None and plan.edits:
        if policy.stale_undo_slots is None:
            raise ValueError("需要 LAB-266")
        stale = policy.stale_undo_slots(plan.edits, versions(policy, BASE_HISTORY), versions(policy, history))
        if not isinstance(stale, tuple) or stale != tuple(s for s in targets if s in stale):
            raise ValueError("版本冲突字段越界、重复或乱序")
        if stale:
            return ("整批暂停，版本已变化：" + "、".join(stale),)
    return tuple(f"拟撤销 {e.slot} {e.action} {e.value or ''}".rstrip() for e in plan.edits) or ("无需撤销",)


def update(policy, context, edits):
    if policy.edit_session_rules is None:
        raise ValueError("需要 LAB-262")
    rules = policy.edit_session_rules(context, RULES, FORMATS.copy(), edits)
    slots = {edit.slot for edit in edits}

    def targeted(rule):
        return (rule.owner == context.owner and rule.session == context.session
                and rule.turn is None and rule.slot in slots)

    if not isinstance(rules, tuple) or not all(isinstance(r, Rule) for r in rules):
        raise ValueError("规则格式错误")
    if tuple(r for r in rules if not targeted(r)) != tuple(r for r in RULES if not targeted(r)):
        raise ValueError("不可修改目标之外的偏好")
    changed = [r for r in rules if targeted(r)]
    if len(changed) != len({r.slot for r in changed}) or any(
        r.slot not in FORMATS or (r.value is not None and r.value not in FORMATS[r.slot]) for r in changed
    ):
        raise ValueError("会话偏好重复或取值无效")
    return rules


def resolve(policy, context, rules):
    if policy.resolve_preferences is None:
        raise ValueError("需要 LAB-261")
    choices = policy.resolve_preferences(context, DEFAULTS.copy(), rules)
    if not isinstance(choices, dict) or set(choices) != set(DEFAULTS):
        raise ValueError("回答选项缺失或越界")
    for slot, choice in choices.items():
        if not isinstance(choice, Choice) or choice.origin not in ("turn", "session", "memory", "default"):
            raise ValueError("未知偏好来源")
        permitted = {r.value for r in rules if r.owner == context.owner and r.slot == slot
                     and r.value is not None and r.session in (None, context.session)
                     and r.turn in (None, context.turn)}
        if choice.value != DEFAULTS[slot] and choice.value not in permitted:
            raise ValueError("不可使用范围外的偏好")
    return choices


def preview(policy, name, edits):
    if policy.preference_impact is None:
        raise ValueError("需要 LAB-263")
    current = CONTEXTS[name]
    following = replace(current, turn=current.turn + 1)
    updated = update(policy, current, edits)
    slots = tuple(e.slot for e in edits)
    views = tuple(resolve(policy, ctx, rules) for ctx in (current, following) for rules in (RULES, updated))
    impacts = policy.preference_impact(slots, *views)
    if not isinstance(impacts, tuple) or any(not isinstance(i, Impact) for i in impacts):
        raise ValueError("影响清单格式无效")
    if tuple(i.slot for i in impacts) != slots:
        raise ValueError("只能按编辑顺序解释本次涉及的字段")
    labels = {"value": "值变化", "origin": "仅来源变化", "same": "无变化"}
    if any(i.current not in labels or i.following not in labels for i in impacts):
        raise ValueError("未知影响类型")
    return tuple(f"{i.slot} 本轮{labels[i.current]}，下轮{labels[i.following]}" for i in impacts)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case.startswith("pref-savepoint-"):
        return savepoint_scene(policy, case)
    if case == "pref-receipt-demo":
        return ("撤销请求 u1 的响应丢失。重试时版本已变化，当前设置恰好符合目标。",
                "如果只有另一个请求 u2 的成功回执，能否说 u1 成功了？")
    if case in RECEIPTS:
        return report_undo(policy, RECEIPTS[case])
    if case == "pref-commit-demo" or case in COMMIT_CASES:
        return commit_preview(policy, case)
    if case == "pref-guard-demo":
        return ("甲把格式改成表格再重置，乙只把语言恢复为继承。两人各自撤销第 1 版编辑。",
                "先列出还需要写入的字段，再圈出其中版本已变化的字段。")
    if case in GUARDED:
        history = GUARDED[case]
        return preview_undo(policy, history[-1], history)
    if case == "pref-version-demo":
        return ("第 0 版使用列表，第 1 版重置格式并指定中文。",
                "第 2 版改用表格，第 3 版再次重置格式。语言一直保持中文。",
                "对照第 1 版与第 3 版，哪些字段的最后变更时间不同？")
    if case in HISTORIES:
        history = HISTORIES[case]
        revisions = versions(policy, history)
        return tuple(f"{s}={history[-1].get(s, '继承') or '默认'} 最后变更版={revisions[s]}" for s in FORMATS)
    if case == "pref-undo-demo":
        return ("原会话继承语言，格式为列表。一次编辑指定中文，并将格式重置为默认。",
                "后来用户把格式改为表格。现在要求撤销第一次编辑，语言能否单独恢复？")
    if case in UNDO_CURRENT:
        return preview_undo(policy, UNDO_CURRENT[case])
    if case == "pref-impact-demo":
        return ("第 3 轮临时使用短段落，本会话原来使用列表，长期偏好为表格。",
                "现在取消会话格式。分别预测保留和取消设置时，第 3 轮与第 4 轮各用什么格式。")
    if case in IMPACTS:
        return preview(policy, *IMPACTS[case])
    if case == "pref-edit-demo":
        return ("长期偏好为表格，会话当前用列表，默认格式为段落。",
                "甲：这个会话用默认格式。", "乙：取消这个会话的格式设置。", "预测甲、乙分别会看到什么格式。")
    if case == "pref-demo":
        return ("长期偏好：英文、表格。", "db 会话：改用列表。",
                "db 第 3 轮：仅本轮用短段落，语言回到默认中文。", "预测第 4 轮和 web 会话的回答格式。")
    name, edits = EDITS.get(case, (case, ()))
    context = CONTEXTS[name]
    rules = update(policy, context, edits) if edits else RULES
    choices = resolve(policy, context, rules)
    return tuple(f"{slot}={choices[slot].value} ({choices[slot].origin})" for slot in DEFAULTS)
