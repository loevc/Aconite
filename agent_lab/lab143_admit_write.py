"""LAB-143 · 在原子回写步骤内决定是否允许更新缓存。

captured 是工作线程读取时的版本，epoch 是提交时的当前版本，cached 是
槽内已有版本或 None。均为非负整数版本。只允许当前版本的结果写入空槽，
或修复比当前版本旧的槽。相同版本已存在时跳过重复写入，不能覆盖比当前
版本新的异常记录。返回严格布尔值。框架保证判定和写入合并为一步。
提示　类比 Go 中用同一把互斥锁保护检查与更新，考虑锁的范围。
复盘　如果把版本检查移到网络调用之前，如何构造反例？
"""

HOOK = "admit_write"


def solve(captured: int, epoch: int, cached: int | None) -> bool:
    raise NotImplementedError("TODO LAB-143")


def check():
    for captured, epoch, cached, wanted in (
        (0, 0, None, True), (0, 0, 0, False), (0, 1, None, False),
        (3, 4, 2, False), (4, 4, 0, True), (4, 4, 4, False),
        (4, 4, 5, False), (5, 4, None, False), (1, 3, 3, False),
    ):
        assert solve(captured, epoch, cached) is wanted, f"{captured=} {epoch=} {cached=}"
