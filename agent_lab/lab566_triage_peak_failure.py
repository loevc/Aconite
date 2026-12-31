"""LAB-566 主操作和清理都报错时，Agent 可以建议重试吗？

error 是一次暂存失败抛出的 Exception，可能包含嵌套 ExceptionGroup。
cleanup_failed 由运行时独立记录。为 True 时保证顶层是两成员组，
依次为主异常与清理异常。为 False 时整个输入都是主异常，即使它
恰好也是两成员组。单练无需完成 LAB-565。

返回 (建议, 诊断元组)。按成员顺序深度优先遍历所有叶子。每项诊断
为 (下标路径, 类别)，路径从根开始，使用从零起的整数元组，单个
根异常的路径为 ()。同一对象出现在不同路径时分别记录。只沿
ExceptionGroup.exceptions 遍历，不追踪异常上下文或原因。

清理子树所有叶子标记为 "cleanup"。主异常中 TimeoutError 或
ConnectionError（含子类）标记为 "transient"，ValueError 及子类
为 "invalid"，其他为 "unknown"。有清理失败或未知错误建议
"inspect"，否则有无效数据建议 "reject"，其余建议 "retry"。
仅给建议，禁止实际重试、修改异常或读取异常消息，避免泄露工单内容。

提示　类比 Go 的 errors.Join，判断某个错误是否存在与保留每个
错误的来源是两件事。复盘　为什么两个超时也可能需要人工检查？
"""

HOOK = "triage_peak_failure"
Finding = tuple[tuple[int, ...], str]


def solve(error: Exception, cleanup_failed: bool) -> tuple[str, tuple[Finding, ...]]:
    raise NotImplementedError("TODO LAB-566")


def check():
    class PrivateError(ValueError):
        def __str__(self):
            raise AssertionError("不应读取异常消息")

    timeout = TimeoutError("工单内容")
    timeout.__cause__ = RuntimeError("不属于异常组")
    assert solve(timeout, False) == ("retry", (((), "transient"),))
    assert solve(PrivateError(), False) == ("reject", (((), "invalid"),))
    assert solve(PermissionError(), False) == ("inspect", (((), "unknown"),))
    pair = ExceptionGroup("主操作", [ConnectionResetError(), timeout])
    assert solve(pair, False) == ("retry", (((0,), "transient"), ((1,), "transient")))
    assert solve(pair, True) == ("inspect", (((0,), "transient"), ((1,), "cleanup")))
    nested = ExceptionGroup("批次", [timeout, pair, PrivateError()])
    assert solve(nested, False) == ("reject", (
        ((0,), "transient"), ((1, 0), "transient"), ((1, 1), "transient"), ((2,), "invalid"),
    ))
    mixed = ExceptionGroup("失败", [PrivateError(), ExceptionGroup("子组", [OSError(), timeout])])
    assert solve(mixed, False) == ("inspect", (
        ((0,), "invalid"), ((1, 0), "unknown"), ((1, 1), "transient"),
    ))
    assert solve(mixed, True) == ("inspect", (
        ((0,), "invalid"), ((1, 0), "cleanup"), ((1, 1), "cleanup"),
    ))
    assert timeout.__cause__.__class__ is RuntimeError
    assert pair.exceptions[1] is timeout and nested.exceptions[0] is timeout
