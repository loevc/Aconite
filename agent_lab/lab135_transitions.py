"""LAB-135 · 逐例比较审核器的两个版本。

gold、before、after 均为样本 ID 到审核码的映射。每份输入必须包含完全
相同的非空样本集，所有值必须来自 comparison.VERDICTS，否则抛 ValueError。
按 ID 对齐，新旧分别与 gold 精确比较。两版都正确标 pass，只有新版正确
标 fix，只有旧版正确标 regression，两版都错标 miss，即使错误码已变化。
按 gold 的插入顺序返回 ID 到标记的字典。不得修改输入。
提示　类比 Go 的表驱动测试。拒绝了错误草稿但理由不对，也会误导改稿。
复盘　如果总通过数保持不变，怎样定位被掩盖的回归？
"""

HOOK = "transitions"


def solve(gold: dict[str, str], before: dict[str, str], after: dict[str, str]) -> dict[str, str]:
    raise NotImplementedError("TODO LAB-135")


def check():
    gold = {"d": "amount", "a": "ok", "b": "cause", "c": "refs"}
    old = {"b": "ok", "c": "refs", "a": "ok", "d": "metric"}
    new = {"c": "ok", "d": "cause", "b": "cause", "a": "ok"}
    copies = gold.copy(), old.copy(), new.copy()
    result = solve(gold, old, new)
    assert list(result.items()) == [("d", "miss"), ("a", "pass"), ("b", "fix"), ("c", "regression")]
    assert copies == (gold, old, new)
    assert solve(gold, old, old)["d"] == "miss"
    for args in (({}, {}, {}), (gold, old, {}), (gold, {**old, "x": "ok"}, new),
                 ({**gold, "a": "bad"}, old, new), (gold, {**old, "b": "bad"}, new),
                 (gold, old, {**new, "c": "bad"})):
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError("检查样本集合和全部审核码")
