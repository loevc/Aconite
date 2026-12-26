"""LAB-76 · 路由前先检查能力，避免工具请求被转交给纯文本模型。

models 中名称唯一。模型需支持 required 的所有能力，context 至少容纳输入
input_tokens 与预留输出 reserve 之和，且 max_output 不小于 reserve。
返回合格模型的名称元组，保持目录顺序。输入 token 非负，预留输出为正。
提示　类比 Java 服务发现时先按接口能力过滤，再做负载均衡。
复盘　不同模型使用不同分词器时，为什么同一条消息不能共用一个 token 计数？
"""

from .routing import Model

HOOK = "eligible"


def solve(models: tuple[Model, ...], required: frozenset[str], input_tokens: int,
          reserve: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-76")


def check():
    need = frozenset({"tools", "json"})
    models = (Model("z", need, 12, 4), Model("b", need, 40, 3),
              Model("c", frozenset({"json"}), 50, 20), Model("a", need | {"vision"}, 20, 8))
    assert solve(models, need, 8, 4) == ("z", "a"), "边界与能力超集"
    assert solve(models, need, 9, 4) == ("a",), "不能只计算输入"
    assert solve(models, frozenset(), 0, 3) == ("z", "b", "c", "a")
    assert solve(models, need, 19, 4) == ()
    assert solve((), need, 1, 1) == ()
