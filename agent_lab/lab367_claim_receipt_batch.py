"""LAB-367 两个工作线程争最后一个查询名额，谁能交出请求？

store.read() 原子返回 (version, state)。prepare(state) 基于该快照重算计划，
返回可信的 LAB-366 ScanBatch，不发送请求。每次尝试只读一次、只准备一次。
若结果是 wait、complete 或 exhausted，直接返回这个只读建议，不写入存储。
它只描述读取时的状态。若为 fetch，调用一次 store.commit(version, batch.state)。
只有返回 True 才能把这一批交给调用方。False 表示冲突，丢弃整批后重新尝试。

attempts 是包含首次在内的最多尝试次数，须为正整数且排除 bool，非法时
在读取之前抛 ValueError。最后一次仍冲突则返回 None，让上层稍后重新调度。
所有依赖异常原样传播，尤其不要自行重试结果不明的写入。不要发 RPC 或休眠。

提示：类比 Java AtomicReference 的 compareAndSet。版本与快照必须成对使用。
复盘：如果输家只更新版本号就复用旧批次，会丢失哪条计费记录？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .receipt_store import ReceiptStore
from .report_receipts import PageLease, PageRequest, PageState, ScanBatch

HOOK = "claim_receipt_batch"


def solve(store: ReceiptStore, prepare: Callable[[PageState], ScanBatch],
          attempts: int) -> ScanBatch | None:
    raise NotImplementedError("TODO LAB-367")


def check():
    empty = PageState("s", (), (), ())
    a = PageRequest("A", PageLease("s", 0, 1, 10))
    b = PageRequest("B", PageLease("s", 1, 2, 10))
    first = ScanBatch("fetch", replace(empty, issued=(a,), active=("A",)), (a,))
    other = replace(empty, issued=(b,), active=("B",))
    second = ScanBatch("fetch", replace(other, issued=(b, a), active=("B", "A")), (a,))
    for won in (True, False):
        store = Mock(spec=ReceiptStore)
        store.read.side_effect = [(3, empty), (9, other)]
        store.commit.side_effect = [False, won]
        prepare = Mock(side_effect=[first, second])
        assert solve(store, prepare, 2) == (second if won else None)
        assert prepare.call_args_list == [call(empty), call(other)]
        assert store.method_calls == [call.read(), call.commit(3, first.state),
                                      call.read(), call.commit(9, second.state)]
    real = ReceiptStore(empty)
    assert solve(real, lambda state: first, 3) == first
    assert real.read() == (1, first.state)
    for action in ("wait", "complete", "exhausted"):
        result = ScanBatch(action, other, wake_at=10 if action == "wait" else None)
        store = Mock(spec=ReceiptStore)
        store.read.return_value = (2, other)
        assert solve(store, lambda state: result, 1) == result
        assert store.method_calls == [call.read()]
    for bad in (True, 0, -1, 1.5):
        store = Mock(spec=ReceiptStore)
        try:
            solve(store, Mock(), bad)
        except ValueError:
            assert not store.method_calls
        else:
            raise AssertionError("尝试次数必须是正整数")
    failure = TimeoutError("写入结果未知")
    store = Mock(spec=ReceiptStore)
    store.read.return_value = (3, empty)
    store.commit.side_effect = failure
    try:
        solve(store, lambda state: first, 3)
    except TimeoutError as exc:
        assert exc is failure
        assert store.method_calls == [call.read(), call.commit(3, first.state)]
    else:
        raise AssertionError("不要把写入异常转换成版本冲突")
