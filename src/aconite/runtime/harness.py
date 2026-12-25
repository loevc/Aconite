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


# ACN-079 · 工作区视图
# 只复制获准材料。工作区持有独立的字符串字典，写入草稿不影响原项目，也不会获得真实主机的访问能力。
@dataclass
class Workspace:
    original: dict[str, str]
    writable: frozenset[str]
    files: dict[str, str] = field(init=False)

    def __post_init__(self):
        self.original = {relative(k): v for k, v in self.original.items()}
        self.files = self.original.copy()

    def read(self, name: str) -> str:
        return self.files[relative(name)]


# ACN-080 · 写入策略
# 读权限不包含写权限。写入前对完整文件检查大小，防止一次生成的大文本挤占后续处理空间。
def edit(space: Workspace, name: str, text: str, limit: int = 65536) -> None:
    if relative(name) not in space.writable:
        raise PermissionError("文件只读")
    if len(text.encode("utf-8")) > limit:
        raise ValueError("草稿超限")
    space.files[name] = text


# ACN-081 · 文件差异
# 用原始快照而非上一次修改作为比较基准。保留换行以发现末尾差异，展示结果只用于阅读。
def changes(space: Workspace) -> dict[str, str]:
    result = {}
    for name, text in space.files.items():
        before = space.original.get(name)
        if before != text:
            diff = unified_diff((before or "").splitlines(True), text.splitlines(True),
                                name if before is not None else "/dev/null", name)
            result[name] = "".join(diff) or "新增空文件"
    return result


# ACN-082 · 受限终端
# 用命令名和参数代替 shell 字符串。只解释内存中的列举、读取、差异三个动词，任何其他请求都拒绝。
def command(space: Workspace, verb: str, arg: str = "") -> str:
    if verb == "read":
        return space.read(arg)
    if verb == "list" and not arg:
        return "\n".join(sorted(space.files))
    if verb == "diff" and not arg:
        return "\n".join(changes(space).values())
    raise PermissionError("不支持的虚拟命令")
