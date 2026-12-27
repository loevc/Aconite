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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "critique-demo":
        return ("可见消息：r2 正文已省略，r1 状态为运行中。", "草稿：r1 出现两次，另有一个陌生编号。")
    issues = inspect_draft(policy, STATUS_ONLY, DRAFTS[case])
    return tuple(f"{item.key or '-'} {item.code}" for item in issues) or ("clean",)
