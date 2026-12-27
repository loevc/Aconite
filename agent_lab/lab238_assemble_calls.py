"""LAB-238 两个调用交错生成，哪个先交给运行时？

Event.data 必须是 JSON 数组。仅接受以下事件，参数个数严格匹配。
open [编号, 工具名] 建立调用，两项都是非空字符串，编号整轮唯一，最多 4 个调用。
piece [编号, 片段] 追加字符串到已打开且未封口的调用，保留全部空白。
seal [编号] 将尚未封口的调用封口，此时累计参数字符串不能为空。
done [] 仅在至少有一个调用且全部已封口时接受，它必须是唯一的最后事件。
任意错误抛 ValueError。成功后按 open 的先后顺序返回 Proposal 元组。
不解析拼好的参数、不执行工具。输入只读。

提示：类比 Go 中按请求编号维护多个状态机。编号封口后仍然要记住它。
复盘：先完成的调用能否在模型返回 done 之前立即执行？
"""

from .model_events import DONE, FIRST, OPEN, OTHER, PAIR, SEAL, SECOND, Event, Proposal, event

HOOK = "assemble_calls"


def solve(events: tuple[Event, ...]) -> tuple[Proposal, ...]:
    raise NotImplementedError("TODO LAB-238")


def check():
    assert solve(PAIR) == (Proposal("r2", "logs", '{"service":"api"}'),
                           Proposal("r1", "status", '{"service":"api"}'))
    assert solve((OPEN, event("piece", "r2", " x "), SEAL, DONE)) == (Proposal("r2", "logs", " x "),)
    many = tuple(e for i in range(5) for e in (
        event("open", str(i), "logs"), event("piece", str(i), "{}"), event("seal", str(i))))
    assert len(solve(many[:12] + (DONE,))) == 4
    for bad in ((), (DONE,), PAIR[:-1], PAIR[:-2] + (DONE,), PAIR + (DONE,), (FIRST, *PAIR),
                (OPEN, OPEN, FIRST, SECOND, SEAL, DONE), (OPEN, SEAL, DONE), (OPEN, FIRST, SEAL, SECOND, DONE),
                (*OTHER, *OTHER, DONE), (*OTHER, OTHER[-1], DONE), (*OTHER, event("done", "extra")),
                (event("open", "", "logs"), *PAIR), (OPEN, event("piece", "r2", 1), SEAL, DONE),
                (Event("open", "["), *PAIR), (Event("open", "{}"), *PAIR), (event("debug"), *PAIR),
                many + (DONE,)):
        try:
            solve(bad)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝整个回合 {bad!r}")
