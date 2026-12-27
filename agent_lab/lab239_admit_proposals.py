"""LAB-239 让运行时决定模型提出的整批调用能否执行。

proposals 来自 238，非空且编号唯一。arguments 必须是 JSON 对象，严格只有 service
一个字段，禁止重复键，值须为非空字符串。服务名和工具名精确匹配，不做大小写或
空白归一化。每个 Option(service, tool) 必须同时出现在价格表和当前授权集合中。
整批禁止重复目标，总价不得超过 budget。价格和预算都是可信的非负整数。
任何失败均抛 ValueError，不回显原始参数。成功按输入顺序返回 Call 元组，保留原编号。
输入只读，不执行工具。

提示：类比 Java JSON 解析器的重复字段检测，想想转成普通字典后还保留了哪些信息。
复盘：单个调用的费用都在预算内，为什么仍需在执行前先检查整批？
"""

from .clarify import Option
from .model_events import ALLOWED, LOG, PRICES, STATUS, WORKER, Call, Proposal

HOOK = "admit_proposals"


def solve(proposals: tuple[Proposal, ...], prices: dict[Option, int], allowed: frozenset[Option],
          budget: int) -> tuple[Call, ...]:
    raise NotImplementedError("TODO LAB-239")


def check():
    first = Proposal("r2", "logs", '{"service":"api"}')
    second = Proposal("r1", "status", ' { "service" : "api" } ')
    pair = (first, second)
    assert solve(pair, PRICES.copy(), ALLOWED, 3) == (Call("r2", LOG), Call("r1", STATUS))
    assert solve((second,), {STATUS: 0}, ALLOWED, 0) == (Call("r1", STATUS),)
    worker = Proposal("w", "status", '{"service":"worker"}')
    assert solve((worker,), PRICES.copy(), frozenset((WORKER,)), 1) == (Call("w", WORKER),)
    bad = [(pair, 2), ((first, worker), 5), ((first, Proposal("b", "logs", first.arguments)), 5)]
    for raw in ('{"service":"worker","service":"api"}', '{"service":"api","tenant":"secret"}',
                '{"service":"api "}', '{"service":true}', '{"service":[]}', '[]', '{', '{}', 'null'):
        bad.append(((first, Proposal("bad", "status", raw)), 5))
    for proposals, budget in bad:
        try:
            solve(proposals, PRICES.copy(), ALLOWED, budget)
        except ValueError as exc:
            assert "secret" not in str(exc)
            continue
        raise AssertionError("应拒绝整批调用")
    try:
        solve(pair, {LOG: 2}, ALLOWED, 5)
    except ValueError:
        return
    raise AssertionError("未定价工具不能执行")
