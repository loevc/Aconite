"""ACN-020 进程内 MCP 工具子集。每个连接独占一个 Session，调用方负责传输和身份。"""

from collections.abc import Callable

from .registry import ToolError

VERSION = "2025-06-18"


class Session:
    """输入是已解码的单个 JSON-RPC 消息。没有批处理、分页、网络或自动重试。"""

    def __init__(self, describe: Callable[[], list[dict]], call: Callable[[str, dict], str]):
        self.describe = describe
        self.call = call
        self.phase = "new"

    def receive(self, message: dict) -> dict | None:
        valid = isinstance(message, dict)
        request_id = message.get("id") if valid else None
        if type(request_id) not in (int, str):
            request_id = None
        envelope = {"jsonrpc": "2.0", "id": request_id}

        def error(code: int, text: str) -> dict:
            return {**envelope, "error": {"code": code, "message": text}}

        if not valid or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return error(-32600, "无效请求")
        method = message["method"]
        params = message.get("params", {})
        if "id" not in message:
            # 通知没有响应。只有完成版本协商后才能进入可调用状态。
            if method == "notifications/initialized" and self.phase == "pending" and isinstance(params, dict):
                self.phase = "ready"
            return None
        if request_id is None:
            return error(-32600, "无效请求编号")
        if not isinstance(params, dict):
            return error(-32602, "参数必须是对象")

        if method == "initialize" and self.phase == "new":
            info = params.get("clientInfo")
            if (not isinstance(params.get("protocolVersion"), str)
                    or not isinstance(params.get("capabilities"), dict)
                    or not isinstance(info, dict)
                    or not all(isinstance(info.get(k), str) for k in ("name", "version"))):
                return error(-32602, "缺少客户端信息")
            # 只提供一个版本。客户端若不支持，应断开而非发送 initialized。
            self.phase = "pending"
            result = {"protocolVersion": VERSION, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "aconite", "version": "0.1.0"}}
        elif self.phase != "ready":
            return error(-32002, "尚未完成初始化")
        elif method == "tools/list":
            result = {"tools": self.describe()}
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments", {})
            if not isinstance(name, str) or not isinstance(args, dict):
                return error(-32602, "工具调用格式无效")
            try:
                text = self.call(name, args)
                failed = False
            except (PermissionError, ValueError, TypeError):
                return error(-32602, "工具不可用或参数无效")
            except ToolError:
                # RPC 已送达，处理函数失败。保留这个区别让上层决定是否换方法。
                text, failed = "工具执行失败", True
            result = {"content": [{"type": "text", "text": text}], "isError": failed}
        else:
            return error(-32601, "不支持的方法")
        return {**envelope, "result": result}
