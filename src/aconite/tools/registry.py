"""ACN-004 模型只见描述，处理函数与授权留在 Runtime。"""

import operator
import platform
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime


class ToolError(Exception):
    """处理函数失败。不要把原始堆栈反馈给模型。"""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: tuple[tuple[str, type], ...]
    handler: Callable[..., str]

    def describe(self) -> dict:
        # 只支持当前用到的两种原始类型，让声明与校验共用字段定义。
        types = {str: "string", int: "integer"}
        properties = {key: {"type": types[t]} for key, t in self.parameters}
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": {
                "type": "object", "properties": properties,
                "required": list(properties), "additionalProperties": False,
            },
        }


class Registry:
    def __init__(self, *tools: Tool):
        self._tools = {}
        for tool in tools:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if not tool.name or tool.name in self._tools:
            raise ValueError("名称为空或重复")
        if len(dict(tool.parameters)) != len(tool.parameters):
            raise ValueError("参数名重复")
        tool.describe()  # 启动时就暴露不支持的参数类型。
        self._tools[tool.name] = tool

    def describe(self, allowed: frozenset[str]) -> list[dict]:
        return [t.describe() for t in self._tools.values() if t.name in allowed]

    def call(self, name: str, args: dict, allowed: frozenset[str]) -> str:
        # 即使提示词已过滤，也必须在执行位置重新授权。禁止通过名字动态导入代码。
        if name not in allowed or name not in self._tools:
            raise PermissionError("工具不可用")
        tool = self._tools[name]
        fields = dict(tool.parameters)
        if not isinstance(args, dict) or args.keys() != fields.keys():
            raise ValueError("参数名称不匹配")
        # bool 是 int 的子类，这里需要精确类型。
        if any(type(args[k]) is not t for k, t in fields.items()):
            raise ValueError("参数类型不匹配")
        try:
            return tool.handler(**args)
        except Exception as exc:
            raise ToolError(f"{name} 执行失败") from exc


def calculate(left: int, op: str, right: int) -> str:
    """只执行一个有限整数运算，不解释模型生成的表达式。"""
    operators = {"+": operator.add, "-": operator.sub, "*": operator.mul}
    if op not in operators or max(abs(left), abs(right)) > 10**9:
        raise ValueError("超出运算范围")
    return str(operators[op](left, right))


def basic_tools() -> Registry:
    return Registry(
        Tool("time", "当前本地时间，带时区", (), lambda: datetime.now().astimezone().isoformat()),
        Tool("system", "操作系统名称", (), platform.system),
        Tool("calculate", "整数加减乘，op 取 + - *，绝对值不超过十亿",
             (("left", int), ("op", str), ("right", int)), calculate),
    )
