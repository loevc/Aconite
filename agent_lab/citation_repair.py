"""仅使用本轮模型可见的工具消息，离线排演引用纠错。"""

from dataclasses import dataclass

from .runtime import Policies
from .tool_receipts import Citation, LOG_CITE, STATUS_CITE, STATUS_ONLY, wire


@dataclass(frozen=True)
class Issue:
    key: str | None
    code: str


HIDDEN = Citation("r2", "omitted")
WRONG = Citation("r1", "ok", 1, "运行中")
EXTRA = Citation("foreign", "ok", 0, "不应回显")
GOOD = (HIDDEN, STATUS_CITE)
GUESS = (LOG_CITE, STATUS_CITE)
DRAFTS = {
    "critique-good": GOOD,
    "critique-guess": GUESS,
    "critique-offset": (HIDDEN, WRONG),
    "critique-mixed": (WRONG, STATUS_CITE, EXTRA),
    "critique-empty": (),
}
CASES = {key: (242, 243) for key in DRAFTS}
CASES["critique-demo"] = ()
PATCHES = {
    "cite-fix": (GUESS, (HIDDEN,)),
    "cite-overwrite": (GUESS, GOOD),
    "cite-partial": ((), (HIDDEN,)),
    "cite-untrusted": (GOOD + (EXTRA,), ()),
    "cite-wrong": ((HIDDEN, WRONG), (WRONG,)),
    "cite-double": ((WRONG, STATUS_CITE), GOOD[::-1]),
}
CASES.update({key: (242, 243, 244) for key in PATCHES})
REPAIRS = {
    "revise-clean": (GOOD, 0, ()),
    "revise-local": (GOOD + (EXTRA,), 0, ()),
    "revise-twice": ((), 2, ((HIDDEN, WRONG), (STATUS_CITE,))),
    "revise-exhaust": ((), 1, ((HIDDEN, WRONG),)),
    "revise-stuck": ((HIDDEN, WRONG), 3, ((WRONG,),)),
    "revise-reject": (GUESS, 2, (GOOD,)),
}
CASES.update({key: (242, 243, 244, 245) for key in REPAIRS})
CASES["revise-demo"] = ()


def inspect_draft(policy, messages, draft):
    if policy.verify_digest is None or policy.citation_issues is None:
        raise ValueError("需要 LAB-242 和 LAB-243")

    def matches(message, citation):
        return policy.verify_digest((message,), (citation,)) is not None

    issues = policy.citation_issues(messages, draft, matches)
    keys = {m.key for m in messages}
    for issue in issues:
        if issue == Issue(None, "foreign"):
            continue
        if issue.key not in keys or issue.code not in ("missing", "duplicate", "state", "content"):
            raise ValueError("反馈只能使用本轮编号和固定错误码")
    return issues


def revise(policy, messages, draft, issues, patch):
    if policy.patch_citations is None:
        raise ValueError("需要 LAB-244")
    keys = tuple(m.key for m in messages)
    candidate = policy.patch_citations(keys, draft, issues, patch)
    if candidate is not None and tuple(c.key for c in candidate) != keys:
        raise ValueError("修订后编号不完整或顺序错误")
    return candidate


def fallback(messages):
    labels = {"omitted": "正文未提供", "conflict": "回执冲突", "timeout": "未按时返回"}
    return tuple(f"{m.key} {m.text if m.state == 'ok' else labels[m.state]}" for m in messages)


def request_patch(messages, issues, scripted_reply):
    feedback = tuple(i for i in issues if i.key is not None)
    requested = {i.key for i in feedback}
    if not requested:
        raise ValueError("没有需要模型修订的编号")
    payload = wire(tuple(m for m in messages if m.key in requested))
    return scripted_reply(payload, feedback)


@dataclass(frozen=True)
class Revision:
    trace: tuple[str, ...]
    accepted: tuple[Citation, ...] | None
    used: int


def run_repair(policy, messages, draft, budget, scripts):
    if policy.repair_action is None:
        raise ValueError("需要 LAB-245")
    previous = None
    lines = []
    used = 0
    for _ in range(budget + 2):
        issues = inspect_draft(policy, messages, draft)
        action = policy.repair_action(previous, issues, budget - used)
        lines.append(f"requests={used} issues={len(issues)} action={action}")
        if action == "publish":
            accepted = policy.verify_digest(messages, draft)
            if issues or accepted is None:
                raise ValueError("最终核验未通过")
            return Revision(tuple(lines), accepted, used)
        if action == "fallback":
            return Revision(tuple(lines), None, used)
        if action == "strip" and issues == (Issue(None, "foreign"),):
            patch = ()
        elif action == "retry" and used < budget and used < len(scripts):
            response = scripts[used]
            patch = request_patch(messages, issues, lambda payload, feedback: response)
            used += 1
        else:
            raise ValueError("修订动作非法、预算不足或脚本耗尽")
        candidate = revise(policy, messages, draft, issues, patch)
        if candidate is None:
            return Revision((*lines, f"requests={used} patch-rejected"), None, used)
        draft, previous = candidate, issues
    raise ValueError("纠错循环未终止")


def repair(policy, draft, budget, scripts, *, observe=None):
    result = run_repair(policy, STATUS_ONLY, draft, budget, scripts)
    if observe is not None:
        observe(result.accepted is not None, result.used)
    if result.accepted is None:
        return (*result.trace, *fallback(STATUS_ONLY))
    return (*result.trace, *(f"{c.key} {c.quote if c.state == 'ok' else c.state}" for c in result.accepted))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "revise-demo":
        return ("初稿缺少 r2 和 r1。第一次修订后 r1 仍有偏移错误。",
                "若此时预算耗尽，运行时可直接报告：", *fallback(STATUS_ONLY))
    if case in REPAIRS:
        return repair(policy, *REPAIRS[case])
    if case in PATCHES:
        draft, patch = PATCHES[case]
        issues = inspect_draft(policy, STATUS_ONLY, draft)
        candidate = revise(policy, STATUS_ONLY, draft, issues, patch)
        if candidate is None:
            return ("patch-rejected",)
        remaining = inspect_draft(policy, STATUS_ONLY, candidate)
        return (f"issues={len(issues)} remaining={len(remaining)}",)
    if case == "critique-demo":
        return ("可见消息：r2 正文已省略，r1 状态为运行中。", "草稿：r1 出现两次，另有一个陌生编号。")
    issues = inspect_draft(policy, STATUS_ONLY, DRAFTS[case])
    return tuple(f"{item.key or '-'} {item.code}" for item in issues) or ("clean",)
