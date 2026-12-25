"""第 12 周 · 隔离的执行环境。"""

# ACN-078 · 虚拟路径
# 只接受显式相对路径，禁止父目录、驱动器和空段。这里使用内存映射，不能把同一规则直接当作真实文件系统的防护。
from dataclasses import dataclass, field
from difflib import unified_diff
from uuid import uuid4


def relative(name: str) -> str:
    if ":" in name or "\\" in name or "\x00" in name:
        raise ValueError("路径含平台特殊字符")
    if any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError("需要规范的相对路径")
    return name
