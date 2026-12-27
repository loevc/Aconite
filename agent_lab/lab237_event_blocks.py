"""LAB-237 把任意分块的字节流拆成事件。这是自定义教学协议。

limit 为非负字节上限，统计整个输入，含注释和分隔符。允许空块。严格 UTF-8，
行尾允许 LF 或 CRLF，拒绝裸 CR。空行结束一块，冒号开头的注释行忽略。空块和
纯注释块跳过。每个非空块先有且仅有一个 event: 字段，随后至少一个 data: 字段。
仅在第一个冒号处分隔，值开头至多移除一个 ASCII 空格。事件名不能为空。
多个 data 值用单个换行连接，可为空。所有字段区分大小写，其他格式均非法。
非空流必须以空行结束，注释也一样。超限、解码失败、格式错误均抛 ValueError，
不返回部分成功的前缀。空流返回空元组。

提示：类似 Java InputStream 的一次 read，返回边界与行尾或字符边界无关。
复盘：如果对每行都用 strip，模型拼接出来的字符串可能发生什么变化？
"""

from .model_events import Event, SAMPLE

HOOK = "event_blocks"


def solve(chunks: tuple[bytes, ...], limit: int) -> tuple[Event, ...]:
    raise NotImplementedError("TODO LAB-237")


def check():
    assert solve((b"",), 0) == ()
    assert solve((b"\n: ping\n\n",), 10) == ()
    for i in range(len(SAMPLE) + 1):
        assert solve((SAMPLE[:i], SAMPLE[i:]), len(SAMPLE)) == (Event("note", "查状态\n 保留空格"),)
    assert solve((b"event:a\ndata:\n\nevent: b\n:hi\ndata: x:y \n\n",), 100) == (
        Event("a", ""), Event("b", "x:y "))
    for bad in (b":hi\n", b"event:x\n\n", b"data:x\n\n", b"event:\ndata:x\n\n",
                b"event:x\nevent:x\ndata:x\n\n", b"event:x\nid:1\ndata:x\n\n",
                b"event:x\rdata:x\n\n", b"event:x\ndata:x\n", bytes([255])):
        try:
            solve((SAMPLE, bad), 2048)
        except ValueError:
            continue
        raise AssertionError(f"必须拒绝整批 {bad!r}")
    try:
        solve((SAMPLE,), len(SAMPLE) - 1)
    except ValueError:
        return
    raise AssertionError("未按原始字节数计费")
