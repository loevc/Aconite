"""LAB-22 · 一轮生成究竟是否完成？

输入是按顺序到达的只读 Frame 迭代器，kind 为 delta 或 done。拼接所有 delta 的
value，保留空白，允许空片段。所有片段合计不得超过 cap 个 UTF-8 字节，cap 非负。
恰好一个末尾 done 且值为 stop 才能返回非空白文本。其他情况均抛 ValueError，
包括未知 kind、length 截断、缺少结束帧、重复结束和结束后继续出字。
遇到确定的错误立即中止读取。正常 stop 后还须确认没有尾随帧。
提示　像处理 HTTP 请求体一样，区分传输结束与业务提交。这里不负责解析动作 JSON。
复盘　若最后一个 delta 已经是合法 JSON，为什么还不能调用工具？
"""

from collections.abc import Iterator

from .streaming import Frame

HOOK = "assemble"


def solve(frames: Iterator[Frame], cap: int) -> str:
    raise NotImplementedError("TODO LAB-22")


def check():
    stop = Frame("done", "stop")
    text = Frame("delta", "查")
    empty = Frame("delta", "")
    assert solve(iter((empty, text, Frame("delta", " "), stop)), 4) == "查 ", "保留空白"
    assert solve(iter((text, stop)), 3) == "查", "刚好达到上限"
    for sequence in ((), (stop,), (text,), (text, stop, stop), (text, stop, empty),
                     (text, Frame("done", "length")), (text, Frame("done", "unknown")),
                     (Frame("delta", " "), stop), (text, Frame("other", "x"), stop),
                     (text, text, stop)):
        try:
            solve(iter(sequence), 5)
        except ValueError:
            continue
        raise AssertionError(sequence)

    def runaway():
        yield text
        raise AssertionError("已超限，不应继续读")

    try:
        solve(runaway(), 2)
    except ValueError:
        return
    raise AssertionError("按 UTF-8 字节计数")
