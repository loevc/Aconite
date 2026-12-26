"""ACN-003 对有限句式做可解释的证据检查。不要把正则当成通用语义理解。"""

import json
import re
from dataclasses import dataclass

from .agents.generation import checked_content
from .llm.client import LLMClient


@dataclass(frozen=True)
class Fact:
    kind: str
    item: str
    evidence: str


def supported(text: str) -> list[Fact]:
    """只认完整、明确的自述。整句匹配避免把“不喜欢”截成“喜欢”。

    课程输入限定为简单陈述，复杂条件、转述和反讽需要人工核对。
    """
    result = []
    for clause in re.split(r"[，。；,;\n]", text):
        evidence = clause.strip()
        match = re.fullmatch(
            r"(?:但是|但)?我(?:现在)?(?:(喜欢|不喜欢)(?:吃)?([\u4e00-\u9fff]{1,8}?)|对([\u4e00-\u9fff]{1,8})过敏)",
            evidence,
        )
        if match:
            verb, food, allergen = match.groups()
            kind = {"喜欢": "like", "不喜欢": "dislike", None: "allergy"}[verb]
            result.append(Fact(kind, food or allergen, evidence))
    return result


def parse_facts(raw: str, source: str) -> list[Fact]:
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {"facts"} or not isinstance(data["facts"], list):
        raise ValueError("需要仅含 facts 数组的对象")
    facts = []
    for row in data["facts"]:
        if not isinstance(row, dict) or set(row) != {"kind", "item", "evidence"}:
            raise ValueError("事实字段不匹配")
        if not all(isinstance(value, str) and value.strip() for value in row.values()):
            raise ValueError("字段必须为非空字符串")
        facts.append(Fact(**row))
    # 严格保持原文顺序，拒绝漏项、伪造证据或擅自改变极性。
    if facts != supported(source):
        raise ValueError("按原文顺序逐条提取，保留否定和过敏信息")
    return facts


def extract(client: LLMClient, source: str, retries: int = 1) -> list[Fact]:
    """只反馈格式与证据错误，网络故障由上层处理，避免无界重试。"""
    if retries < 0:
        raise ValueError("重试数不能为负")
    prompt = (
        '按顺序提取明确的饮食自述。仅输出 {"facts":[{"kind":"like",'
        '"item":"香菜","evidence":"我喜欢香菜"}]}。kind 取 like/dislike/allergy，'
        "evidence 为完整分句，保留转折词，不含标点。原文为 " + json.dumps(source, ensure_ascii=False)
    )
    feedback = ""
    for attempt in range(retries + 1):
        # 长度限制需要重新考虑生成预算，不能用格式纠错提示盲目重发。
        raw = checked_content(client.chat(prompt + feedback))
        try:
            return parse_facts(raw, source)
        except ValueError as exc:
            if attempt == retries:
                raise
            feedback = f"\n上次输出未通过校验，请修正。原因为 {exc}"
