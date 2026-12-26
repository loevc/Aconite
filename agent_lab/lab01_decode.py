"""LAB-01 · 把模型文本变成一种明确的动作。

补全 solve。输入为 JSON 字符串。顶层对象只允许一个字段。
tool 对应非空白字符串，返回未经修剪的工具名。finish 必须是布尔真，返回 None。
其他输入一律抛 ValueError。重复 JSON 键也应拒绝，避免两个消费者理解不同。
提示　想想 Java 反序列化前如何保留字段出现顺序，查 json.loads 的 object_pairs_hook。
复盘　为什么解码后仍然不能直接调用同名函数？
"""

HOOK = "decode"


def solve(raw: str) -> str | None:
    raise NotImplementedError("TODO LAB-01")


def check():
    assert solve('{"tool":"logs"}') == "logs", "读日志"
    assert solve('{"tool":" x "}') == " x ", "解码不改名"
    assert solve('{"finish":true}') is None, "结束"
    for raw in ('{', '[]', '{}', '{"tool":1}', '{"tool":" "}', '{"finish":1}',
                '{"finish":false}', '{"tool":"a","finish":true}',
                '{"tool":"a","tool":"b"}', '{"action":"disk"}'):
        try:
            solve(raw)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {raw}")
