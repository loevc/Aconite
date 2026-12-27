"""LAB-101 · 将模型给出的日志参数转换为严格的 Query。

args 是上游已解码且已排除重复键的 JSON 对象。必须有 service 和 minutes，
可选 limit，拒绝其他键。service 为 1 至 32 个 ASCII 字符，首字符必须是
小写字母，其余只允许小写字母、数字和连字符。minutes 为 1 至 60 的整数。
limit 缺省为 2，若提供必须是 1 至 20 的整数。布尔、浮点、数字字符串均非法。
不修剪、不转换、不修改输入；任一错误均抛 ValueError。这里只验证格式，不授权。
提示　类比 Java DTO 的严格反序列化。Python 中 bool 与 int 的继承关系值得检查。
复盘　为什么工单号和用户身份不能直接采用模型提交的字段？
"""

from .logtool import Query

HOOK = "arguments"


def solve(args: dict[str, object]) -> Query:
    raise NotImplementedError("TODO LAB-101")


def check():
    base = {"service": "db-2", "minutes": 1}
    assert solve(base) == Query("db-2", 1, 2)
    assert base == {"service": "db-2", "minutes": 1}
    assert solve(dict(base, service="a" * 32, minutes=60, limit=20)) == Query("a" * 32, 60, 20)
    assert solve(dict(base, service="a", limit=1)) == Query("a", 1, 1)
    bad = [{}, {"service": "a"}, {"minutes": 1}, dict(base, ticket="other")]
    bad.extend(dict(base, service=s) for s in ("", "1a", "A", "db ", "a\n", "a_1", "a２", "a"*33, None))
    for key, upper in (("minutes", 60), ("limit", 20)):
        bad.extend(dict(base, **{key: v}) for v in (True, False, 1.0, "1", None, 0, upper + 1))
    for args in bad:
        try:
            solve(args)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {args}")
