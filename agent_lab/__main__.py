"""从仓库根目录运行 python -m agent_lab。"""

from importlib import import_module
from pathlib import Path
import sys

from .runtime import Policies, run


def main(command="demo"):
    policies = Policies()
    paths = sorted(Path(__file__).parent.glob("lab[0-9][0-9]_*.py"))
    if command not in ("demo", "practice", "next"):
        paths = [p for p in paths if p.name[3:5] == command]
        if not paths:
            print("请使用 demo、practice、next 或两位题号")
            return 2
    if command != "demo":
        for path in paths:
            lesson = import_module(f".{path.stem}", __package__)
            try:
                lesson.check()
            except NotImplementedError:
                print("待补全", path.name)
                if command == "practice":
                    continue
                return 1
            except Exception as exc:
                print("未通过", path.name, type(exc).__name__, exc)
                return 1
            print("通过", path.name)
            setattr(policies, lesson.HOOK, lesson.solve)
    if command in ("demo", "practice"):
        state = run(policies)
        for i, event in enumerate(state.events, 1):
            print(i, event.tool, "→", event.value)
        print(state.result, "尝试次数", len(state.attempts))
    return 0


if __name__ == "__main__":
    if not __debug__:
        sys.exit("公开验收依赖 assert，请关闭 Python 优化模式")
    sys.exit(main(*sys.argv[1:]))
