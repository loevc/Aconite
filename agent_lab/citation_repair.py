"""仅使用本轮模型可见的工具消息，离线排演引用纠错。"""

from dataclasses import dataclass

from .runtime import Policies
from .tool_receipts import Citation, LOG_CITE, STATUS_CITE, STATUS_ONLY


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


def play(policy: Policies, case: str) -> tuple[str, ...]:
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
