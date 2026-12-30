"""LAB-485 读取归档索引后恰好发布新代次，旧块什么时候才能回收？

实现上下文管理器，供调用方使用 with solve(store) as generation。
ReceiptArchive 的发布逻辑见 context_checkpoint。store.current 为当前
代次，store.images[g] 保存不可变索引和同代块，store.readers[g] 是
正的活跃读者数，无读者时没有该键。发布者持同一把非重入锁。

进入时在 store.lock 保护下选定当前代次并登记一个读者。向调用方
交出代次整数，整个读取期间不能占用锁，否则发布者和嵌套读者会阻塞。
退出时在锁内注销本次登记。最后一位读者离开时移除其计数键，
若该代次已不是当前代次，同时移除对应 images 项。不要动其他代次。
正常退出和异常退出都要清理，异常原样传播。无需完成 LAB-484。

提示　类比 Java 的 try-with-resources。画出两个读者先后进入、
发布者切换索引、两个读者逆序退出时的引用计数。注意读取 current
和增加计数之间能否允许发布。复盘　若把惰性迭代器带出 with，
下一次读取依赖的块还一定存在吗？
"""

from collections.abc import Iterator
from contextlib import contextmanager

from .context_checkpoint import ReceiptArchive

HOOK = "pin_receipt_archive"


@contextmanager
def solve(store: ReceiptArchive) -> Iterator[int]:
    raise NotImplementedError("TODO LAB-485")
    yield  # 保留生成器接口，补全时替换为实际交付的代次


def check():
    class GuardedArchive(ReceiptArchive):
        @property
        def current(self):
            assert self.lock.locked(), "必须持锁读取代次"
            return self._current

        @current.setter
        def current(self, value):
            self._current = value

    store = GuardedArchive((), {})

    def unlocked():
        assert store.lock.acquire(blocking=False), "读取期间不能占用发布锁"
        store.lock.release()

    with solve(store) as first:
        unlocked()
        assert first == 1 and store.readers == {1: 1}
        with solve(store) as second:
            unlocked()
            assert second == 1 and store.readers == {1: 2}
            store.publish((), {})
            assert set(store.images) == {1, 2}
        unlocked()
        assert store.readers == {1: 1} and 1 in store.images
        failure = OSError("读取中断")
        try:
            with solve(store) as third:
                unlocked()
                assert third == 2 and store.readers == {1: 1, 2: 1}
                store.publish((), {})
                raise failure
        except OSError as exc:
            assert exc is failure
        else:
            raise AssertionError("不得吞掉读取异常")
        unlocked()
        assert set(store.images) == {1, 3} and store.readers == {1: 1}
    unlocked()
    assert set(store.images) == {3} and not store.readers
    with solve(store) as current:
        unlocked()
        assert current == 3
    assert set(store.images) == {3} and not store.readers
