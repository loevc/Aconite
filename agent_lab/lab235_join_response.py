"""LAB-235 收齐单个工具调用的响应后才能解码。

parts 已按请求编号隔离，片段可乱序。index 为 0 到 255 的整数，越界无效。
同一序号完全相同的片段仅计一次，正文或 last 标记不同则无效。最多一个不同的末片，
不能有比它序号更大的片段。去重后总字节数超过非负 limit 也无效。
以上错误优先返回 Response("invalid")。否则没有末片或从 0 到末片之间有缺号时
返回 Response("pending")。完整时按序拼接字节后严格解码 UTF-8，失败返回 invalid，
成功返回 Response("ready", 正文)，允许空正文。始终检查整批，不修改输入。

提示：类似 Java ByteBuffer 分段接收，汉字的多个字节可能分属两个片段。
复盘：已收到末片，为什么还不能立刻把内容交给模型？
"""

from .inflight import HEAD, NEW, TAIL, Part, Response

HOOK = "join_response"


def solve(parts: tuple[Part, ...], limit: int) -> Response:
    raise NotImplementedError("TODO LAB-235")


def check():
    def piece(i, last=True, data=b""):
        return Part(NEW.key, i, last, data)

    assert solve((TAIL, HEAD, HEAD), 12) == Response("ready", "连接超时")
    assert solve((piece(0),), 0) == Response("ready", "")
    for parts in ((), (HEAD,), (TAIL,), (HEAD, piece(2)), (piece(255),)):
        assert solve(parts, 12) == Response("pending")
    for parts in ((piece(-1),), (piece(256),), (piece(0), piece(1)), (piece(0), piece(1, False)),
                  (piece(0), piece(0, False)), (HEAD, TAIL, piece(0, False, b"x")),
                  (piece(0, True, bytes([255])),), (piece(3, False, b"x" * 13),)):
        assert solve(parts, 12) == Response("invalid"), parts
    assert solve((HEAD, TAIL), 11) == Response("invalid")
