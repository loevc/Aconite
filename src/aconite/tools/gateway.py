"""ACN-021 本地调用与协议调用共享执行器。授权取自应用上下文，忽略模型自称的身份。"""

from .access import Access, Grant
from .approval import Approvals
from .audit import Executor
from .catalog import Capability, Catalog
from .discovery import Discovery
from .mcp import Session
from .registry import Tool


class Gateway:
    def __init__(self, executor: Executor, actor: Access, domains: tuple[str, ...]):
        self.executor = executor
        self.actor = actor
        self.discovery = Discovery(executor.catalog, actor.visible(executor.catalog), domains)

    def describe(self) -> list[dict]:
        return self.executor.catalog.registry.describe(self.discovery.candidates)

    def call(self, name: str, args: dict) -> str:
        # 发现只优化候选集。攻击者可以猜到名字，最终必须由 Executor 独立判权。
        # 模型入口不接收审批票据，需人工确认的动作交给可信调用方。
        return self.executor.execute(self.actor, name, args)

    def session(self) -> Session:
        return Session(self.describe, self.call)


def diagnostic_gateway() -> Gateway:
    """用户有模拟重启能力，但当前只授权查询。重启处理函数仅返回文本。"""
    catalog = Catalog(
        Capability(Tool("logs", "模拟日志", (), lambda: "no space"), "database", "db"),
        Capability(Tool("disk", "模拟磁盘", (), lambda: "100%"), "host", "disk"),
        Capability(Tool("restart", "模拟重启", (), lambda: "simulated"), "database", "db", "execute"),
    )
    scope = frozenset({Grant("logs", "db", "read"), Grant("disk", "disk", "read")})
    actor = Access("reader", "diagnose", scope | {Grant("restart", "db", "execute")}, scope)
    gateway = Gateway(Executor(catalog, Approvals()), actor, ("database", "host"))
    gateway.discovery.expand()
    return gateway


def exchange() -> tuple[list[dict], Executor]:
    """客户端侧按顺序发送消息，保留成功和越权响应供对照阅读。"""
    gateway = diagnostic_gateway()
    rpc = gateway.session()
    results = []

    def request(method: str, **params) -> dict:
        reply = rpc.receive({"jsonrpc": "2.0", "id": len(results) + 1,
                             "method": method, "params": params})
        if reply is None:
            raise RuntimeError("请求没有响应")
        results.append(reply)
        return reply

    hello = request("initialize", protocolVersion="2025-06-18", capabilities={},
                    clientInfo={"name": "reader", "version": "1"})
    if hello.get("result", {}).get("protocolVersion") != "2025-06-18":
        raise RuntimeError("协议版本不兼容")
    rpc.receive({"jsonrpc": "2.0", "method": "notifications/initialized"})
    request("tools/list")
    request("tools/call", name="logs")
    gateway.discovery.expand("host")
    request("tools/list")
    request("tools/call", name="disk")
    request("tools/call", name="restart")
    return results, gateway.executor


if __name__ == "__main__":
    replies, executor = exchange()
    print(replies, executor.events, sep="\n")
