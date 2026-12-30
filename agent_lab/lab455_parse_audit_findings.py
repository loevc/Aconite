"""LAB-455 模型输出的 JSON 异常清单能直接交给归并对账吗？

text 是模型生成的字符串，high 是可信的非负版本上界，limit 是非负行数
上限。只接受一份标准 JSON 文档，允许外围空白。返回 (状态, 错误行号,
清单元组)。行号从 1 开始，文档级错误和成功时填 None。任何失败都返回
空元组，不能把已通过的前缀交给 LAB-454。

1. 解析失败或出现 NaN、Infinity、-Infinity 返回 syntax。顶层不是数组
   返回 root。数组长度超过 limit 返回 limit，优先于任何行错误。
2. 按原顺序找第一条错误。每行必须是恰好两项的数组，否则 shape。
   第一项必须是 1 到 high 的整数，否则 revision。布尔、浮点和字符串
   一律拒绝。第二项必须是下方 STATUSES 中的字符串，否则 status。
   若版本小于上一行返回 order。同一行按上述顺序裁决。
3. 成功返回 ("ok", None, 由 (版本, 状态) 组成的元组)。保留重复版本，
   包括状态不同的重复项。不得排序、去重、转换类型或剥离 Markdown。

提示　类比 Java 反序列化后校验 DTO。留意 Python 的 bool 与 int 关系，
以及 json.loads 的 parse_constant。自动修补会掩盖生成器的错误。
复盘　如果模型不断返回同一种格式错误，怎样给出有用反馈并限制重试？
"""

STATUSES = frozenset(("orphan", "mismatch", "unpaired", "pending", "legacy", "drift", "verified"))
HOOK = "parse_audit_findings"
Row = tuple[int, str]


def solve(text: str, high: int, limit: int) -> tuple[str, int | None, tuple[Row, ...]]:
    raise NotImplementedError("TODO LAB-455")


def check():
    import json

    assert solve(" []\n", 0, 0) == ("ok", None, ())
    rows = tuple((i, status) for i, status in enumerate(sorted(STATUSES), 1))
    assert solve(json.dumps(rows), 7, 7) == ("ok", None, rows)
    assert solve('[[2,"drift"],[2,"legacy"]]', 2, 2) == ("ok", None, ((2, "drift"), (2, "legacy")))
    for text in ("", "[] []", "```json\n[]\n```", "[NaN]", "[Infinity]", "[[-Infinity]]"):
        assert solve(text, 1, 0) == ("syntax", None, ())
    for text in ("null", "{}", '"[]"', "true"):
        assert solve(text, 1, 0) == ("root", None, ())
    assert solve("[null]", 1, 0) == ("limit", None, ())
    for bad in (None, [], [1], [1, "legacy", 2], {"revision": 1, "status": "legacy"}):
        assert solve(json.dumps([bad]), 2, 1) == ("shape", 1, ())
    for revision in (True, False, 1.0, "1", None, [], 0, -1, 3):
        assert solve(json.dumps([[revision, "legacy"]]), 2, 1) == ("revision", 1, ())
    for status in ("unknown", "Legacy", "legacy ", None, [], {}, True):
        assert solve(json.dumps([[2, "pending"], [1, status]]), 2, 2) == ("status", 2, ())
    assert solve('[[2,"drift"],[1,"legacy"],null]', 2, 3) == ("order", 2, ())
    assert solve('[[1,"drift"],[3,null]]', 2, 2) == ("revision", 2, ())
