"""子进程仅为恢复演练建立已知样本，拒绝覆盖已有数据库。"""

from pathlib import Path
import sys

from .journal import connect
from .runtime import Policies, run


def seed(path: Path, gap: bool):
    path.touch(exist_ok=False)
    initial = run(Policies(), limit=2)
    with connect(path) as db, db:
        db.execute("BEGIN")
        db.execute("INSERT INTO heads VALUES ('DB-7', 2)")
        for index, event in enumerate(initial.events, 1):
            if gap and index == 1:
                continue
            db.execute("INSERT INTO journal VALUES ('DB-7', ?, ?, ?)", (index, event.tool, event.value))


if __name__ == "__main__":
    seed(Path(sys.argv[1]), sys.argv[2] == "gap")
