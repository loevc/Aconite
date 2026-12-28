"""模拟两个续发者向同一个本地分页收件箱投递。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from .localized_report import LOST_KEY, SAMPLE_MESSAGES, PageKey


CASES = {"inbox-demo": (), "inbox-race": (283,), "inbox-conflict": (283,),
         "inbox-gap": (283,), "inbox-repeat": (283,)}
CASES.update({"inbox-publish-demo": (), "inbox-publish-partial": (284,), "inbox-publish-ready": (284,),
              "inbox-publish-old": (284,), "inbox-publish-hole": (284,), "inbox-publish-flow": (283, 284)})


@contextmanager
def inbox():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "pages.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE pages(
                delivery TEXT NOT NULL, revision INTEGER NOT NULL, number INTEGER NOT NULL,
                body TEXT NOT NULL, PRIMARY KEY(delivery, revision, number))""")
            db.execute("INSERT INTO pages VALUES ('d7', 4, 1, ?)", (SAMPLE_MESSAGES[0],))
            db.execute("""CREATE TABLE published(
                delivery TEXT PRIMARY KEY, revision INTEGER NOT NULL, total INTEGER NOT NULL)""")
            db.commit()
        yield path


def rows(db):
    return tuple(db.execute("SELECT * FROM pages ORDER BY delivery, revision, number"))


def attempt(path, receive, key, body, start=None):
    with closing(sqlite3.connect(path)) as db:
        if start is not None:
            start.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            before = rows(db)
            status = receive(db, key, body)
            if not db.in_transaction:
                raise ValueError("事务由收件箱管理")
            after = rows(db)
            if status == "accepted":
                record = (key.delivery, key.revision, key.number, body)
                if after != tuple(sorted((*before, record))):
                    raise ValueError("接收结果与新增页不一致")
            elif status not in ("duplicate", "conflict", "gap") or after != before:
                raise ValueError("非首次接收不可修改收件箱")
        return status


def race(path, receive, bodies):
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(attempt, path, receive, LOST_KEY, body, start) for body in bodies]
        return tuple(job.result() for job in jobs)


def visible_pages(db, delivery):
    return tuple(db.execute("""
        SELECT p.revision, p.number, p.body FROM published h
        JOIN pages p ON p.delivery=h.delivery AND p.revision=h.revision
        WHERE h.delivery=? AND p.number BETWEEN 1 AND h.total ORDER BY p.number
    """, (delivery,)))


def publish_once(path, publish, revision, total):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = rows(db)
        heads = {d: (r, n) for d, r, n in db.execute("SELECT * FROM published")}
        status = publish(db, "d7", revision, total)
        if not db.in_transaction or rows(db) != before:
            raise ValueError("发布不得改写页面或结束事务")
        if status == "published":
            if "d7" in heads and revision <= heads["d7"][0]:
                raise ValueError("发布版本必须前进")
            numbers = [n for d, r, n, _ in before if d == "d7" and r == revision]
            if len(numbers) != total or any(n != i for i, n in enumerate(numbers, 1)):
                raise ValueError("不能发布不完整的报告")
            heads["d7"] = (revision, total)
        elif status not in ("pending", "conflict", "duplicate", "stale"):
            raise ValueError("未知发布结果")
        if heads != {d: (r, n) for d, r, n in db.execute("SELECT * FROM published")}:
            raise ValueError("发布指针与返回状态不一致")
        return status


def publish_scene(policy, case):
    if case == "inbox-publish-demo":
        return ("第 3 版完整可读。第 4 版声明有三页，目前只收到前两页。",
                "读者此时应看到哪个版本？如果第 4 版发布后又收到第 3 版的发布请求呢？")
    if policy.publish_report is None:
        raise ValueError("需要 LAB-284")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO pages VALUES ('d7', 3, 1, '旧版结论')")
            db.execute("INSERT INTO published VALUES ('d7', 3, 1)")
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (SAMPLE_MESSAGES[1],))
            if case == "inbox-publish-hole":
                db.execute("INSERT INTO pages VALUES ('d7', 4, 4, '越界页')")
            elif case in ("inbox-publish-ready", "inbox-publish-old"):
                db.execute("INSERT INTO pages VALUES ('d7', 4, 3, ?)", (SAMPLE_MESSAGES[2],))

        def preview(revision, total):
            status = publish_once(path, policy.publish_report, revision, total)
            with closing(sqlite3.connect(path)) as reader:
                pages = visible_pages(reader, "d7")
            return f"{status}，读者可见 " + "、".join(f"v{r}/{n} {body}" for r, n, body in pages)

        trace = [preview(4, 3)]
        if case == "inbox-publish-flow":
            if policy.receive_page is None:
                raise ValueError("需要 LAB-283")
            attempt(path, policy.receive_page, PageKey("d7", 4, 3), SAMPLE_MESSAGES[2])
            trace.append(preview(4, 3))
        elif case == "inbox-publish-old":
            trace.append(preview(3, 1))
        return tuple(trace)


@dataclass(frozen=True)
class Bookmark:
    delivery: str
    revision: int
    total: int
    next_page: int


@dataclass(frozen=True)
class Reading:
    revision: int
    number: int
    body: str
    bookmark: Bookmark | None


CASES.update({"inbox-read-demo": (), "inbox-read-next": (285,), "inbox-read-restart": (285,),
              "inbox-read-expired": (285,), "inbox-read-replay": (285,), "inbox-read-flow": (284, 285)})


def read_turn(path, read, bookmark, delivery="d7"):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        head = db.execute("SELECT revision, total FROM published WHERE delivery=?", (delivery,)).fetchone()
        result = read(db, delivery, bookmark)
        if not db.in_transaction:
            raise ValueError("读取不得结束调用方事务")
        if bookmark is None and head is None:
            if result is not None:
                raise ValueError("不可读取未发布的报告")
            return None
        revision, total, number = (*head, 1) if bookmark is None else (
            bookmark.revision, bookmark.total, bookmark.next_page)
        row = db.execute("SELECT body FROM pages WHERE delivery=? AND revision=? AND number=?",
                         (delivery, revision, number)).fetchone()
        if row is None:
            if result is not None:
                raise ValueError("旧页缺失，不得拼接新版本")
            return None
        if not isinstance(result, Reading) or (result.revision, result.number, result.body) != (revision, number, row[0]):
            raise ValueError("读取结果与指定版本或页码不一致")
        if number == total:
            if result.bookmark is not None:
                raise ValueError("末页不可继续")
        elif result.bookmark != Bookmark(delivery, revision, total, number + 1):
            raise ValueError("书签未指向同版下一页")
        return result


def read_scene(policy, case):
    if case == "inbox-read-demo":
        return ("用户读完第 3 版第一页后，第 4 版发布。用户说“继续”。",
                "如果旧版第二页已经清理，能否直接展示新版第二页？")
    if policy.read_report is None:
        raise ValueError("需要 LAB-285")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            db.executemany("INSERT INTO pages VALUES ('d7', 3, ?, ?)", ((1, "旧版观察"), (2, "旧版结论")))
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, '新版结论')")
            db.execute("INSERT INTO published VALUES ('d7', 3, 2)")
        first = read_turn(path, policy.read_report, None)
        if case == "inbox-read-flow":
            if policy.publish_report is None:
                raise ValueError("需要 LAB-284")
            if publish_once(path, policy.publish_report, 4, 2) != "published":
                raise ValueError("第 4 版应当发布成功")
        else:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE published SET revision=4 WHERE delivery='d7'")
                if case == "inbox-read-expired":
                    db.execute("DELETE FROM pages WHERE delivery='d7' AND revision=3")
        cursor = None if case == "inbox-read-restart" else first.bookmark
        readings = [first, read_turn(path, policy.read_report, cursor)]
        if case == "inbox-read-replay":
            readings.append(read_turn(path, policy.read_report, cursor))
        return tuple(f"v{r.revision}/{r.number} {r.body}" if r else "书签已失效，请从最新版重新阅读。"
                     for r in readings)


@dataclass(frozen=True)
class ReadingFocus:
    delivery: str
    turn: int
    bookmark: Bookmark | None


DISK = ReadingFocus("d7", 3, Bookmark("d7", 4, 2, 2))
NETWORK = ReadingFocus("d8", 4, Bookmark("d8", 2, 2, 2))
FOCUS_CASES = {
    "inbox-focus-next": (5, None, (NETWORK, DISK)),
    "inbox-focus-named": (5, "d7", (NETWORK, DISK)),
    "inbox-focus-break": (6, None, (NETWORK, DISK)),
    "inbox-focus-done": (5, None, (DISK, ReadingFocus("d8", 4, None))),
    "inbox-focus-unknown": (5, "d9", (NETWORK, DISK)),
    "inbox-focus-flow": (5, None, (NETWORK, DISK)),
}
CASES.update({name: (286,) for name in FOCUS_CASES})
CASES.update({"inbox-focus-demo": (), "inbox-focus-flow": (285, 286)})


def focus_scene(policy, case):
    if case == "inbox-focus-demo":
        return ("第 3 轮读了磁盘报告，第 4 轮读完网络报告。第 5 轮用户说“继续”。",
                "能自动接着读磁盘报告吗？如果用户点名磁盘报告呢？")
    if policy.choose_bookmark is None:
        raise ValueError("需要 LAB-286")
    turn, named, history = FOCUS_CASES[case]
    choice = policy.choose_bookmark(turn, named, history)
    notices = {"ask": "请指定要继续阅读的报告。", "end": "这份报告已读完。",
               "missing": "没有找到对应的阅读记录。"}
    if isinstance(choice, str) and choice in notices:
        return (notices[choice],)
    if not isinstance(choice, Bookmark) or not any(
        item.bookmark == choice and (item.delivery == named if named is not None else item.turn == turn - 1)
        for item in history
    ):
        raise ValueError("不可使用无关或虚构的书签")
    if case != "inbox-focus-flow":
        return (f"续读 {choice.delivery} v{choice.revision} 第 {choice.next_page} 页",)
    return read_choice(policy, choice)


def read_choice(policy, choice):
    if policy.read_report is None:
        raise ValueError("需要 LAB-285")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, '磁盘结论')")
            db.execute("INSERT INTO pages VALUES ('d8', 2, 1, '网络观察'), ('d8', 2, 2, '网络结论')")
            db.execute("INSERT INTO published VALUES ('d7', 4, 2), ('d8', 2, 2)")
        page = read_turn(path, policy.read_report, choice, choice.delivery)
        if page is None:
            return ("书签已失效，请从最新版重新阅读。",)
        return (f"{choice.delivery} v{page.revision}/{page.number} {page.body}",)


@dataclass(frozen=True)
class MenuItem:
    title: str
    service: str
    day: str
    turn: int


MENU_FIELDS = ("service", "day", "turn")
MENU_LABELS = {"service": "服务", "day": "日期", "turn": "阅读轮次"}
MENU_HISTORY = (DISK, NETWORK, ReadingFocus("d9", 5, Bookmark("d9", 1, 2, 2)),
                ReadingFocus("d10", 6, Bookmark("d10", 1, 2, 2)))
MENU_CASES = {
    "inbox-menu-distinct": (DISK, NETWORK),
    "inbox-menu-same": (DISK, NETWORK),
    "inbox-menu-grid": MENU_HISTORY,
    "inbox-menu-expired": (DISK, NETWORK, ReadingFocus("d8", 5, Bookmark("d8", 3, 2, 2))),
    "inbox-menu-finished": (DISK, NETWORK, ReadingFocus("d7", 5, None)),
    "inbox-menu-flow": MENU_HISTORY,
}
CASES.update({name: (287,) for name in MENU_CASES})
CASES.update({"inbox-menu-demo": (), "inbox-menu-flow": (286, 287)})


def menu_scene(policy, case):
    if case == "inbox-menu-demo":
        return ("两份报告都叫“连接诊断”，分别来自订单和库存服务，阅读轮次也不同。",
                "如果服务名已足够区分两份报告，选项里还需要展示阅读轮次或内部编号吗？")
    history = MENU_CASES[case]
    if case == "inbox-menu-flow":
        if policy.choose_bookmark is None:
            raise ValueError("需要 LAB-286")
        if policy.choose_bookmark(8, None, history) != "ask":
            raise ValueError("隔轮且没有点名，需要先澄清")
    if policy.menu_fields is None:
        raise ValueError("需要 LAB-287")
    # 仅用当前可读书签生成展示元数据。旧记录不能替代已读完或失效的新记录。
    available = {
        focus.bookmark: MenuItem("连接诊断", service, day, focus.turn)
        for focus, service, day in zip(MENU_HISTORY, ("订单", "库存", "订单", "库存"),
                                       ("周一", "周一", "周二", "周二"), strict=True)
    }
    if case == "inbox-menu-distinct":
        available[DISK.bookmark] = MenuItem("磁盘诊断", "订单", "周一", DISK.turn)
    latest = {item.delivery: item for item in sorted(history, key=lambda item: item.turn)}
    shown = tuple(item.bookmark for item in sorted(latest.values(), key=lambda item: -item.turn)
                  if item.bookmark in available)
    items = tuple(available[bookmark] for bookmark in shown)
    if not items:
        return ("没有可继续阅读的报告。",)
    fields = policy.menu_fields(items)
    if not isinstance(fields, tuple) or fields != tuple(name for name in MENU_FIELDS if name in fields):
        raise ValueError("展示字段未知、重复或顺序错误")
    labels = tuple(item.title + "".join(f" · {MENU_LABELS[name]} {getattr(item, name)}" for name in fields)
                   for item in items)
    if len(set(labels)) != len(labels):
        raise ValueError("选项仍有重名")
    lines = ("请选择要续读的报告。", *(f"{n}. {label}" for n, label in enumerate(labels, 1)))
    if case == "inbox-pick-flow":
        return (*lines, *pick_scene(policy, case, shown))
    if case == "inbox-chat-flow":
        return (*lines, *chat_scene(policy, case, shown))
    return lines


@dataclass(frozen=True)
class ReadingMenu:
    menu_id: str
    shown: tuple[Bookmark, ...]


MENU_CASES["inbox-pick-flow"] = (DISK, NETWORK)
PICKS = {
    "inbox-pick-reorder": ("m4", 2, (DISK.bookmark, NETWORK.bookmark)),
    "inbox-pick-revoked": ("m4", 2, (NETWORK.bookmark,)),
    "inbox-pick-changed": ("m4", 2, (NETWORK.bookmark, Bookmark("d7", 5, 2, 2))),
    "inbox-pick-stale": ("m3", 2, (NETWORK.bookmark, DISK.bookmark)),
    "inbox-pick-range": ("m4", 3, (NETWORK.bookmark, DISK.bookmark, MENU_HISTORY[2].bookmark)),
    "inbox-pick-flow": ("m4", 2, (DISK.bookmark, NETWORK.bookmark)),
}
CASES.update({name: (288,) for name in PICKS})
CASES.update({"inbox-pick-demo": (), "inbox-pick-flow": (285, 287, 288)})


def pick_scene(policy, case, shown=(NETWORK.bookmark, DISK.bookmark)):
    if case == "inbox-pick-demo":
        return ("刚才的选项是 1. 库存服务，2. 订单服务。现在候选排序反了，用户回复“第 2 个”。",
                "应当读哪份报告？如果订单报告的访问权限已撤销呢？")
    reply_id, index, current = PICKS[case]
    return resolve_pick(policy, shown, reply_id, index, current, case == "inbox-pick-flow")


def resolve_pick(policy, shown, reply_id, index, current, read):
    if policy.resolve_menu_pick is None:
        raise ValueError("需要 LAB-288")
    menu = ReadingMenu("m4", shown)
    choice = policy.resolve_menu_pick(menu, reply_id, index, current)
    notices = {"ignore": "回复对应其他菜单，未读取报告。", "invalid": "请按原菜单编号重新选择。",
               "refresh": "该选项已失效，请刷新菜单。"}
    if isinstance(choice, str) and choice in notices:
        return (notices[choice],)
    if (not isinstance(choice, Bookmark) or reply_id != menu.menu_id or not 1 <= index <= len(shown)
            or choice != shown[index - 1] or choice not in current):
        raise ValueError("选择与原菜单或当前可读书签不一致")
    if read:
        return read_choice(policy, choice)
    return (f"已选原菜单第 {index} 项，续读第 {choice.next_page} 页。",)


MENU_REPLIES = {
    "inbox-text-number": " 第２个 ",
    "inbox-text-change": "选第一项，改选第二项",
    "inbox-text-either": "第一项或第二项",
    "inbox-text-negate": "不要选第二项",
    "inbox-text-cancel": "取消",
    "inbox-text-range": "选第三项",
    "inbox-text-flow": "选1，改选第２个",
}
CASES.update({name: (289,) for name in MENU_REPLIES})
CASES.update({"inbox-text-demo": (), "inbox-text-range": (288, 289), "inbox-text-flow": (285, 288, 289)})


def text_scene(policy, case):
    if case == "inbox-text-demo":
        return ("菜单有两项。甲说“选1，改选第２个”，乙说“第一项或第二项”，丙说“不要选第二项”。",
                "三句话都提到第二项。哪些回复足以确定用户的选择？")
    if policy.parse_menu_reply is None:
        raise ValueError("需要 LAB-289")
    text = MENU_REPLIES[case]
    result = policy.parse_menu_reply(text)
    if result == "cancel":
        return ("已取消本次续读。",)
    if result == "clarify":
        return ("请明确选择一项，或回复“取消”。",)
    if type(result) is not int or not 1 <= result <= 9:
        raise ValueError("菜单回复必须是单个有效编号或已知意图")
    if case in ("inbox-text-range", "inbox-text-flow"):
        reply_id, _, current = PICKS["inbox-pick-reorder"]
        return resolve_pick(policy, (NETWORK.bookmark, DISK.bookmark), reply_id, result, current,
                            case == "inbox-text-flow")
    return (f"识别到编号 {result}，等待原菜单核验。",)


@dataclass(frozen=True)
class MenuReply:
    menu_id: str
    message_id: str
    text: str


@dataclass(frozen=True)
class MenuState:
    remaining: int
    seen: tuple[MenuReply, ...] = ()
    status: str = "open"


VAGUE = MenuReply("m4", "a", "第一项或第二项")
PICK_TWO = MenuReply("m4", "b", "选第二项")
CHATS = {
    "inbox-chat-repeat": (VAGUE, VAGUE, PICK_TWO, PICK_TWO),
    "inbox-chat-limit": (VAGUE, MenuReply("m4", "c", "选第三项"), PICK_TWO),
    "inbox-chat-old": (MenuReply("m3", "a", "取消"), VAGUE, PICK_TWO),
    "inbox-chat-cancel": (MenuReply("m4", "d", "不看了"), PICK_TWO),
    "inbox-chat-flow": (VAGUE, VAGUE, PICK_TWO, PICK_TWO),
}
MENU_CASES["inbox-chat-flow"] = (DISK, NETWORK)
CASES.update({name: (289, 290) for name in CHATS})
CASES.update({"inbox-chat-demo": (), "inbox-chat-flow": (285, 287, 288, 289, 290)})


def chat_scene(policy, case, shown=(NETWORK.bookmark, DISK.bookmark)):
    if case == "inbox-chat-demo":
        return ("本次菜单允许两次作答。第一条含糊回复因网络重试到达两次，随后用户明确选了第二项。",
                "应该扣几次作答机会？如果明确选择也重复到达，正文应该读取几次？")
    if policy.advance_menu is None or policy.parse_menu_reply is None:
        raise ValueError("需要 LAB-289 和 LAB-290")
    menu = ReadingMenu("m4", shown)
    state = MenuState(2)
    trace = []
    for reply in CHATS[case]:
        parsed = []

        def parse(text):
            if parsed or text != reply.text or state.status != "open" or reply.menu_id != menu.menu_id:
                raise ValueError("不可重复解析或处理其他菜单的回复")
            if any(old.message_id == reply.message_id for old in state.seen):
                raise ValueError("消息重放不得再次解析")
            parsed.append(policy.parse_menu_reply(text))
            return parsed[0]

        updated, action = policy.advance_menu(menu, state, reply, parse)
        if not isinstance(updated, MenuState) or type(updated.remaining) is not int or updated.remaining < 0:
            raise ValueError("缺少有效的菜单状态")
        if action == "ignore":
            if updated != state or parsed:
                raise ValueError("忽略回复不得修改状态或执行解析")
            trace.append("忽略回复")
            continue
        if not parsed or updated.seen != state.seen + (reply,) or updated.remaining != state.remaining - 1:
            raise ValueError("消息记录或作答次数不一致")
        state = updated
        if state.status == "open" and not state.remaining:
            raise ValueError("作答次数已用完，不得继续追问")
        if type(action) is int:
            if state.status != "selected" or type(parsed[0]) is not int or parsed[0] != action or not 1 <= action <= len(shown):
                raise ValueError("不可读取未经确认的选项")
            trace.append(f"确认第 {action} 项")
            if case == "inbox-chat-flow":
                trace.extend(resolve_pick(policy, shown, reply.menu_id, action, (DISK.bookmark, NETWORK.bookmark), True))
        else:
            labels = {"open": ("ask", "请重新选择"), "exhausted": ("stop", "作答次数已用完"),
                      "cancelled": ("cancel", "已取消续读")}
            if state.status not in labels or action != labels[state.status][0]:
                raise ValueError("菜单状态与动作不一致")
            trace.append(labels[state.status][1])
    return tuple(trace)


CASES.update({"inbox-restore-demo": (), "inbox-restore-open": (291,), "inbox-restore-done": (291,),
              "inbox-restore-rollback": (291,), "inbox-restore-flow": (289, 290, 291)})


def create_menu_log(db):
    db.execute("""CREATE TABLE menu_log(
        menu_id TEXT NOT NULL, seq INTEGER NOT NULL, message_id TEXT NOT NULL,
        text TEXT NOT NULL, status TEXT NOT NULL, PRIMARY KEY(menu_id, seq))""")


def seed_menu_log(path, case):
    with closing(sqlite3.connect(path)) as db:
        create_menu_log(db)
        db.executemany("INSERT INTO menu_log VALUES (?, ?, ?, ?, ?)", (
            ("m3", 1, "b", "取消", "cancelled"),
            ("m4", 1, VAGUE.message_id, VAGUE.text, "open"),
        ))
        db.commit()
        if case in ("inbox-restore-done", "inbox-restore-rollback", "inbox-restore-flow"):
            db.execute("INSERT INTO menu_log VALUES ('m4', 2, 'b', ?, 'selected')", (PICK_TWO.text,))
            if case == "inbox-restore-done":
                db.commit()
            else:
                db.rollback()


def restore_scene(policy, case):
    if case == "inbox-restore-demo":
        return ("菜单有两次机会。含糊回复 a 已提交，明确选择 b 写入后事务回滚。",
                "重新打开数据库后，a 和 b 先后重投。哪一条应该再次解析？")
    if policy.restore_menu is None:
        raise ValueError("需要 LAB-291")
    with inbox() as path:
        seed_menu_log(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            state = policy.restore_menu(db, "m4", 2)
            if not db.in_transaction:
                raise ValueError("恢复不得结束调用方事务")
        expected = MenuState(0, (VAGUE, PICK_TWO), "selected") if case == "inbox-restore-done" else MenuState(1, (VAGUE,))
        if not isinstance(state, MenuState) or state != expected or type(state.remaining) is not int:
            raise ValueError("恢复结果与已提交日志不一致")
        trace = [f"恢复状态 {state.status}，剩余 {state.remaining} 次，已处理 {len(state.seen)} 条"]
        if case == "inbox-restore-flow":
            if policy.advance_menu is None or policy.parse_menu_reply is None:
                raise ValueError("需要 LAB-289 和 LAB-290")
            menu = ReadingMenu("m4", (NETWORK.bookmark, DISK.bookmark))
            for reply in (VAGUE, PICK_TWO):
                parsed = []

                def parse(text):
                    if parsed or reply == VAGUE or text != reply.text:
                        raise ValueError("不得重新解析已处理的消息或改写原文")
                    parsed.append(policy.parse_menu_reply(text))
                    return parsed[0]

                updated, action = policy.advance_menu(menu, state, reply, parse)
                if reply == VAGUE and (action != "ignore" or updated != state):
                    raise ValueError("重投消息不可再次扣减机会")
                if reply == PICK_TWO and (parsed != [2] or action != 2 or updated != MenuState(0, (VAGUE, PICK_TWO), "selected")):
                    raise ValueError("新回复没有正确使用最后一次机会")
                state = updated
                trace.append(f"消息 {reply.message_id} 动作 {action}，剩余 {state.remaining} 次")
        return tuple(trace)


CASES.update({"inbox-append-demo": (), "inbox-append-race": (292,), "inbox-append-repeat": (292,),
              "inbox-append-conflict": (292,), "inbox-append-stale": (292,), "inbox-append-flow": (291, 292)})


def append_once(path, append, reply, status, expected=1, start=None):
    with closing(sqlite3.connect(path)) as db:
        if start is not None:
            start.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            query = "SELECT * FROM menu_log ORDER BY menu_id, seq"
            before = tuple(db.execute(query))
            outcome = append(db, reply, expected, status)
            if not db.in_transaction:
                raise ValueError("菜单事务由调用方结束")
            if outcome == "appended":
                row = (reply.menu_id, expected + 1, reply.message_id, reply.text, status)
                before = tuple(sorted((*before, row)))
            elif outcome not in ("replay", "conflict", "stale", "closed"):
                raise ValueError("未知日志写入结果")
            if tuple(db.execute(query)) != before:
                raise ValueError("日志变更与返回结果不一致")
        return outcome


def race_menu(path, append):
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(append_once, path, append, reply, status, 1, start)
                for reply, status in ((PICK_TWO, "selected"), (MenuReply("m4", "c", "取消"), "cancelled"))]
        return tuple(job.result() for job in jobs)


def append_scene(policy, case):
    if case == "inbox-append-demo":
        return ("两位执行者都读到只剩一次机会。A 收到选择，B 收到取消，二者都基于第 1 条日志。",
                "如果先提交的执行者丢了确认，重试时如何区分已写入和被另一条消息抢先？")
    append = policy.append_menu
    if append is None:
        raise ValueError("需要 LAB-292")
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open")
        if case in ("inbox-append-race", "inbox-append-flow"):
            a, b = race_menu(path, append)
            if sorted((a, b)) != ["appended", "stale"]:
                raise ValueError("相同前缀只允许一条新回复成功提交")
            trace = [f"选择 {a}，取消 {b}"]
            if case == "inbox-append-flow":
                if policy.restore_menu is None:
                    raise ValueError("需要 LAB-291")
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("PRAGMA query_only=ON")
                    db.execute("BEGIN")
                    state = policy.restore_menu(db, "m4", 2)
                winner = PICK_TWO if a == "appended" else MenuReply("m4", "c", "取消")
                terminal = "selected" if a == "appended" else "cancelled"
                if state != MenuState(0, (VAGUE, winner), terminal):
                    raise ValueError("重启后的状态与胜出消息不一致")
                trace.append(f"恢复 {state.status}，剩余 {state.remaining} 次")
        elif case == "inbox-append-stale":
            trace = [append_once(path, append, PICK_TWO, "selected", 0)]
        else:
            trace = [append_once(path, append, PICK_TWO, "selected")]
            changed = case == "inbox-append-conflict"
            reply = MenuReply("m4", "b", "取消") if changed else PICK_TWO
            trace.append(append_once(path, append, reply, "cancelled" if changed else "selected"))
        with closing(sqlite3.connect(path)) as db:
            count = db.execute("SELECT count(*) FROM menu_log WHERE menu_id='m4'").fetchone()[0]
        return (*trace, f"本菜单已提交 {count} 条")


RETRY_CASES = {
    # 本次回复、抢先提交的消息及状态、重试额度、预期写入结果、允许对外返回的动作
    "inbox-retry-limit": (MenuReply("m4", "d", "不确定"), (VAGUE, "open"), 1, ("stale", "appended"), "stop"),
    "inbox-retry-cancel": (PICK_TWO, (MenuReply("m4", "c", "取消"), "cancelled"), 1, ("stale",), "ignore"),
    "inbox-retry-busy": (PICK_TWO, (VAGUE, "open"), 0, ("stale",), "busy"),
    "inbox-retry-replay": (PICK_TWO, (PICK_TWO, "selected"), 1, ("replay",), "ignore"),
    "inbox-retry-flow": (PICK_TWO, (VAGUE, "open"), 1, ("stale", "appended"), 2),
}
CASES["inbox-retry-demo"] = ()
for _case in RETRY_CASES:
    CASES[_case] = ((285, 288) if _case == "inbox-retry-flow" else ()) + (289, 290, 291, 292, 293)


def retry_scene(policy, case):
    if case == "inbox-retry-demo":
        return ("还可作答两次。A 收到“不确定”，准备追问。B 先提交了另一条含糊回复。",
                "A 写入时发现版本已变。重新读取后，A 的回复会用掉最后一次机会。")
    if policy.retry_menu is None:
        raise ValueError("需要 LAB-293")
    reply, rival, budget, outcomes, expected = RETRY_CASES[case]
    menu = ReadingMenu("m4", (NETWORK.bookmark, DISK.bookmark))
    trace, reads, proposals, writes = [], [], [], []
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_menu_log(db)

        def load():
            if len(reads) != len(writes) or len(reads) > budget:
                raise ValueError("读取次数超出本轮额度")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                state = policy.restore_menu(db, menu.menu_id, 2)
            reads.append(state)
            trace.append(f"读取版本 {len(state.seen)}，剩余 {state.remaining} 次")
            return state

        def decide(state):
            if len(reads) != len(proposals) + 1 or state != reads[-1]:
                raise ValueError("每次决策须使用刚读取的状态")
            updated, action = policy.advance_menu(menu, state, reply, policy.parse_menu_reply)
            proposals.append((updated.status, action))
            trace.append(f"提议 {action}")
            return updated, action

        def append(version, status):
            if (len(proposals) != len(writes) + 1 or proposals[-1][1] == "ignore"
                    or (version, status) != (len(reads[-1].seen), proposals[-1][0])):
                raise ValueError("写入必须对应本轮有效提议")
            if not writes:
                if append_once(path, policy.append_menu, *rival, expected=0) != "appended":
                    raise ValueError("竞争消息应先提交")
                trace.append(f"另一连接先提交 {rival[1]}")
            result = append_once(path, policy.append_menu, reply, status, version)
            writes.append(result)
            trace.append(f"追加 {status} → {result}")
            return result

        action = policy.retry_menu(budget, load, decide, append)
        rounds = 2 if budget and outcomes[0] == "stale" else 1
        if (tuple(writes) != outcomes or len(reads) != rounds or len(proposals) != rounds
                or action != expected or type(action) is not type(expected)
                or (outcomes[-1] == "appended" and proposals[-1][1] != action)):
            raise ValueError("重试轨迹或最终动作与提交结果不一致")
        trace.append(f"最终动作 {action}")
        if case == "inbox-retry-flow":
            trace.extend(resolve_pick(policy, menu.shown, menu.menu_id, action, tuple(reversed(menu.shown)), True))
        return tuple(trace)


def play(policy, case):
    if case.startswith("inbox-retry-"):
        return retry_scene(policy, case)
    if case.startswith("inbox-append-"):
        return append_scene(policy, case)
    if case.startswith("inbox-restore-"):
        return restore_scene(policy, case)
    if case == "inbox-chat-flow":
        return menu_scene(policy, case)
    if case.startswith("inbox-chat-"):
        return chat_scene(policy, case)
    if case.startswith("inbox-text-"):
        return text_scene(policy, case)
    if case == "inbox-pick-flow":
        return menu_scene(policy, case)
    if case.startswith("inbox-pick-"):
        return pick_scene(policy, case)
    if case.startswith("inbox-menu-"):
        return menu_scene(policy, case)
    if case.startswith("inbox-focus-"):
        return focus_scene(policy, case)
    if case.startswith("inbox-read-"):
        return read_scene(policy, case)
    if case.startswith("inbox-publish-"):
        return publish_scene(policy, case)
    if case == "inbox-demo":
        return ("第 1 页已入库。A、B 都看到第 2 页确定未送达，于是同时续发。",
                "若两者正文不同，后到者能否覆盖先到者？第 3 页先到时又该怎么办？")
    receive = policy.receive_page
    if receive is None:
        raise ValueError("需要 LAB-283")
    with inbox() as path:
        if case in ("inbox-race", "inbox-conflict"):
            second = SAMPLE_MESSAGES[1] if case == "inbox-race" else "另一份正文"
            results = race(path, receive, (SAMPLE_MESSAGES[1], second))
            expected = "duplicate" if case == "inbox-race" else "conflict"
            if sorted(results) != ["accepted", expected]:
                raise ValueError("并发投递应恰好新增一页，并区分重放与冲突")
            trace = [f"A={results[0]}，B={results[1]}"]
        else:
            order = (3, 2, 3) if case == "inbox-gap" else (2, 3, 2)
            trace = []
            for n in order:
                status = attempt(path, receive, PageKey("d7", 4, n), SAMPLE_MESSAGES[n - 1])
                trace.append(f"第 {n} 页 {status}")
        with closing(sqlite3.connect(path)) as db:
            return (*trace, "已提交页码 " + ",".join(str(row[2]) for row in rows(db)))
