"""LAB-301 证据不足，还剩 3 个预算单位，Agent 应该补查哪几份日志？

label 是 LAB-300 给出的可信结论。findings 是已核验记录。Check.target 只表示
检查可能补齐的证据类型与采集源，并不保证结果。候选名唯一，成本均为正整数。

先验证 budget 是非负整数且不是 bool，否则抛 ValueError。只在 symptom 或
insufficient 时制定计划。若当前请求已有 pass，补查 drop 也无法排除矛盾，返回空元组。
已有独立 drop 和 rule 时也不补查。其他请求的记录和候选一概忽略。

只选 allowed 且 read_only 的 drop 或 rule 检查。可选一项或两项，合计成本不超过
budget。将所选 target 与已有记录合并后，必须存在一对来源 origin 不同的 drop、rule。
按总成本、检查数量、排序后的名称元组依次取最小值。返回按字典序排列的名称元组。
没有完整可行方案就返回 ()，不花预算做半套检查。不执行检查，也不修改输入。

提示：像在 Go 中评估一组不可变的查询计划。分别挑两个最低价可能选到同一来源。
复盘：为什么实际探针回执是 pass 时，必须回到 LAB-300 重新判断？
"""

from dataclasses import replace

from .report_verdict import AUDIT, GATEWAY, MIRROR, OPTIONS, PROBE, Check, Finding

HOOK = "plan_evidence"


def solve(trace: str, label: str, findings: tuple[Finding, ...],
          options: tuple[Check, ...], budget: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-301")


def check():
    drop, rule = GATEWAY.target, AUDIT.target
    for bad in (-1, True, 1.5, "2"):
        try:
            solve("t7", "supported", (), (), bad)
        except ValueError:
            continue
        raise AssertionError("预算应先验证")
    for label in ("supported", "conflict"):
        assert solve("t7", label, (), OPTIONS, 10) == ()
    assert solve("t7", "insufficient", (), OPTIONS, 2) == ()
    assert solve("t7", "symptom", (), OPTIONS[::-1], 3) == ("gateway-rules", "probe-log")
    assert solve("t7", "insufficient", (drop,), OPTIONS, 1) == ()
    assert solve("t7", "insufficient", (drop,), OPTIONS, 5) == ("gateway-rules", "probe-log")
    assert solve("t7", "insufficient", (drop, MIRROR.target), OPTIONS, 2) == ("probe-log",)
    assert solve("t7", "insufficient", (rule,), OPTIONS, 1) == ("gateway-log",)
    assert solve("t7", "insufficient", (rule,), OPTIONS, 0) == ()
    assert solve("t7", "insufficient", (drop, rule), OPTIONS, 9) == ()
    assert solve("t7", "insufficient", (replace(drop, kind="pass"),), OPTIONS, 9) == ()
    assert solve("t7", "insufficient", (replace(rule, trace="x"),), OPTIONS, 1) == ()
    assert solve("t7", "insufficient", (drop,), (replace(PROBE, target=replace(rule, kind="timeout")),), 9) == ()
    tied = (MIRROR, PROBE, replace(AUDIT, name="z", cost=3), replace(AUDIT, name="y", cost=3))
    assert solve("t7", "insufficient", (drop,), tied, 3) == ("y",)
    alt = replace(GATEWAY, name="alpha", target=replace(drop, trace="other"))
    assert solve("other", "insufficient", (replace(rule, trace="other"),), (*OPTIONS, alt), 1) == ("alpha",)
