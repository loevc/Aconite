"""把已核验的诊断内容交给受限的双语模板，原始引用由运行时保管。"""

from dataclasses import dataclass, replace

from .preferences import CONTEXTS, FORMATS, RULES, resolve


@dataclass(frozen=True)
class Part:
    key: str
    required: bool
    zh: str | None
    en: str | None
    refs: tuple[int, ...] = ()


@dataclass(frozen=True)
class Selection:
    language: str
    keys: tuple[str, ...]


REPORT = (
    Part("finding", True, "疑似磁盘已满", "The disk may be full", (3, 4, 2)),
    Part("detail", False, "磁盘使用率为 100%", "Disk usage is 100%", (2,)),
    Part("limit", True, "尚未确认停机原因", "The cause of the outage is unconfirmed"),
)
INCOMPLETE = (*REPORT[:-1], replace(REPORT[-1], en=None))
CASES = {
    "local-demo": (), "local-list": (270,), "local-fallback": (270,), "local-short": (270,),
    "local-turn": (261, 270), "local-next": (261, 270), "local-web": (261, 270),
}
CONTEXT = {"local-turn": "pref-once", "local-next": "pref-next", "local-web": "pref-elsewhere"}

EXTENDED = (
    *REPORT[:2],
    Part("volume", False, "数据卷只读", "The data volume is read-only", (5,)),
    Part("probe", False, "探测超时", "Probe timed out", (6,)),
    REPORT[-1],
)
FULL = Selection("中文", tuple(p.key for p in EXTENDED))
MINIMUM = Selection("中文", ("finding", "limit"))
CASES.update({"local-fit-demo": (), "local-fit-exact": (271,), "local-fit-small": (271,),
              "local-fit-cover": (271,), "local-fit-table": (271,), "local-fit-en": (270, 271)})


def render(parts, selection, style):
    if not isinstance(selection, Selection) or selection.language not in FORMATS["language"]:
        raise ValueError("无效的报告语言")
    keys = selection.keys
    if not isinstance(keys, tuple) or keys != tuple(p.key for p in parts if p.key in keys):
        raise ValueError("内容编号越界、重复或乱序")
    if any(p.required and p.key not in keys for p in parts):
        raise ValueError("不得丢弃必要内容")
    chinese = selection.language == "中文"
    lines = []
    for part in parts:
        if part.key not in keys:
            continue
        phrase = part.zh if chinese else part.en
        if not phrase:
            raise ValueError("所选语言缺少译文")
        if part.refs:
            phrase += " [" + ",".join(map(str, part.refs)) + "]"
        lines.append(phrase)
    if style == "列表":
        return tuple("- " + line for line in lines)
    if style == "表格":
        header = "| 诊断 |" if chinese else "| Diagnosis |"
        return (header, "| --- |", *(f"| {line} |" for line in lines))
    stop = "。" if chinese else ". "
    return ((stop.join(lines) + stop).rstrip(),)


def payload(parts, selection, style):
    return "\n".join(render(parts, selection, style)).encode("utf-8")


PAGE_LIMITS = {"local-pages-one": 132, "local-pages-two": 102, "local-pages-three": 101,
               "local-pages-stop": 90, "local-pages-table": 132}
CASES.update({name: (272,) for name in PAGE_LIMITS})
CASES["local-pages-demo"] = ()


def page_bytes(parts, selection, style, number, total):
    return f"[{number}/{total}]\n".encode() + payload(parts, selection, style)


def page_scene(policy, case):
    if case == "local-pages-demo":
        return ("完整列表正文 126 字节，每条消息上限 102 字节。每页重复结论、原始引用和限制说明。",
                "三个细节依次增加 30、22、19 字节。页码 [1/2] 加换行占 6 字节，能分几页发完？")
    if policy.paginate_report is None:
        raise ValueError("需要 LAB-272")
    style = "表格" if case == "local-pages-table" else "列表"
    cap = PAGE_LIMITS[case]
    pages = policy.paginate_report(EXTENDED, FULL, style, cap)
    if pages is None:
        return ("暂停发送，无法完整分页",)
    return checked_pages(pages, style, cap)


def checked_pages(pages, style, cap):
    if not isinstance(pages, tuple) or not pages:
        raise ValueError("分页计划必须为非空元组")
    messages = []
    details = []
    for number, page in enumerate(pages, 1):
        if not isinstance(page, Selection) or page.language != FULL.language:
            raise ValueError("分页不得改变报告语言")
        data = page_bytes(EXTENDED, page, style, number, len(pages))
        if len(data) > cap:
            raise ValueError("分页超过消息上限")
        keys = [k for k in page.keys if k not in MINIMUM.keys]
        if not keys:
            raise ValueError("存在空白细节页")
        details.extend(keys)
        messages.append(data.decode())
    if details != [p.key for p in EXTENDED if not p.required]:
        raise ValueError("细节缺失、重复或跨页乱序")
    return tuple(messages)


def fit_scene(policy, case):
    style = "表格" if case == "local-fit-table" else "列表"
    minimum = len(payload(EXTENDED, MINIMUM, "列表"))
    if case == "local-fit-demo":
        return (f"必要内容用中文列表发送需要 {minimum} 字节，表格需要 {len(payload(EXTENDED, MINIMUM, '表格'))} 字节。",
                "磁盘使用率重复引用 [2]，数据卷和探测结果各增加一条证据。预算只够两项时如何取舍？")
    available = FULL
    budget = minimum
    if case == "local-fit-small":
        budget -= 1
    elif case == "local-fit-cover":
        budget = len(payload(EXTENDED, FULL, style)) - 1
    elif case == "local-fit-en":
        if policy.localize_report is None:
            raise ValueError("需要 LAB-270")
        available = policy.localize_report(EXTENDED, "英文", style)
        budget = len(payload(EXTENDED, available, style)) - 1
    if policy.fit_report is None:
        raise ValueError("需要 LAB-271")
    result = policy.fit_report(EXTENDED, available, style, budget)
    if result is None:
        required = Selection(available.language, tuple(p.key for p in EXTENDED if p.required))
        if len(payload(EXTENDED, required, style)) <= budget:
            raise ValueError("必要内容仍可发送")
        return (f"暂停发送，必要内容超过 {budget} 字节",)
    size = checked_size(result, available, style, budget)
    return (f"正文 {size}/{budget} 字节", *render(EXTENDED, result, style))


def checked_size(result, available, style, budget):
    if (not isinstance(result, Selection) or result.language != available.language
            or not isinstance(result.keys, tuple) or any(k not in available.keys for k in result.keys)):
        raise ValueError("不得改变语言或添加未选内容")
    size = len(payload(EXTENDED, result, style))
    if size > budget:
        raise ValueError("报告超过字节上限")
    return size


@dataclass(frozen=True)
class Delivery:
    budget: int
    max_messages: int
    allow_summary: bool


DELIVERIES = {
    "local-route-direct": Delivery(126, 1, False),
    "local-route-pages": Delivery(102, 2, True),
    "local-route-summary": Delivery(101, 2, True),
    "local-route-ask": Delivery(101, 2, False),
    "local-route-single": Delivery(102, 1, True),
    "local-route-stop": Delivery(54, 3, True),
}
CASES.update({"local-route-demo": (), "local-route-direct": (273,), "local-route-pages": (272, 273),
              "local-route-summary": (271, 272, 273), "local-route-ask": (272, 273),
              "local-route-single": (271, 273), "local-route-stop": (273,)})


def route_scene(policy, case):
    if case == "local-route-demo":
        return ("用户最多接收两条消息，每条 101 字节。完整列表需要三页。",
                "甲允许删减细节，乙未说明能否删减。分别应尝试哪些方案，什么时候需要追问？")
    return plan_messages(policy, DELIVERIES[case])


def plan_messages(policy, limits, publish=None):
    if policy.plan_delivery is None:
        raise ValueError("需要 LAB-273")
    direct = payload(EXTENDED, FULL, "列表")
    minimum = payload(EXTENDED, MINIMUM, "列表")
    plans = {}
    attempts = set()

    def probe(kind):
        if kind not in ("pages", "summary") or kind in attempts:
            raise ValueError("方案未知或重复试算")
        attempts.add(kind)
        if kind == "pages":
            if limits.max_messages < 2:
                raise ValueError("只允许单条消息")
            if policy.paginate_report is None:
                raise ValueError("需要 LAB-272")
            pages = policy.paginate_report(EXTENDED, FULL, "列表", limits.budget)
            if pages is None:
                return None
            plans[kind] = checked_pages(pages, "列表", limits.budget)
        else:
            if not limits.allow_summary:
                raise ValueError("用户未允许删减")
            if policy.fit_report is None:
                raise ValueError("需要 LAB-271")
            result = policy.fit_report(EXTENDED, FULL, "列表", limits.budget)
            if result is None:
                raise ValueError("必要内容应能装入单条消息")
            checked_size(result, FULL, "列表", limits.budget)
            plans[kind] = (payload(EXTENDED, result, "列表").decode(),)
        return len(plans[kind])

    decision = policy.plan_delivery(limits, len(direct), len(minimum), probe)
    if decision == "stop":
        return ("暂停发送，必要说明无法装入消息。",)
    if decision == "ask":
        return ("完整报告无法按当前限制发送，是否允许删减可选细节？",)
    if decision == "direct" and len(direct) <= limits.budget:
        messages = (direct.decode(),)
        return publish(messages) if publish else messages
    if not isinstance(decision, str) or decision not in plans or len(plans[decision]) > limits.max_messages:
        raise ValueError("方案未经验证或超过消息条数上限")
    return publish(plans[decision]) if publish else plans[decision]


@dataclass(frozen=True)
class Reply:
    question: str
    revision: int
    choice: str


QUESTION = "q7"
REVISION = 4
REPLIES = {
    "local-reply-summary": Reply("q7", 4, "summary"),
    "local-reply-full": Reply("q7", 4, "full"),
    "local-reply-cancel": Reply("q7", 4, "cancel"),
    "local-reply-vague": Reply("q7", 4, "unclear"),
    "local-reply-old": Reply("q6", 4, "summary"),
    "local-reply-changed": Reply("q7", 3, "summary"),
}
CASES.update({name: (274,) for name in REPLIES})
CASES.update({"local-reply-demo": (), "local-reply-summary": (271, 272, 273, 274),
              "local-reply-full": (272, 273, 274)})


def reply_scene(policy, case):
    if case == "local-reply-demo":
        return ("报告第 4 版需要三条消息，当前最多两条。用户可选本次允许摘要、全文分三条或取消。",
                "一条同意摘要的回复引用第 3 版，另一条只说“你看着办”。哪条能直接恢复发送？")
    return resume(policy, REPLIES[case])


def resume(policy, reply, publish=None):
    if policy.resume_delivery is None:
        raise ValueError("需要 LAB-274")
    limits = DELIVERIES["local-route-ask"]
    result = policy.resume_delivery(QUESTION, REVISION, limits, 3, reply)
    notices = {
        "ignore": "回复属于其他问题，当前问题仍待确认。",
        "refresh": "报告已更新，请基于新版本重新确认。",
        "cancel": "已取消本次发送。",
        "clarify": "请选择本次允许摘要、全文分三条或取消。",
    }
    if isinstance(result, str) and result in notices:
        return (notices[result],)
    if (not isinstance(result, Delivery) or reply.question != QUESTION or reply.revision != REVISION
            or result.budget != limits.budget or type(result.allow_summary) is not bool
            or type(result.max_messages) is not int):
        raise ValueError("无效的恢复计划或回复已失效")
    if (reply.choice, result.max_messages, result.allow_summary) not in (
            ("summary", 2, True), ("full", 3, False)):
        raise ValueError("恢复计划超出本次授权")
    return plan_messages(policy, result, publish)


@dataclass(frozen=True)
class ReplyEvent:
    seq: int
    reply: Reply


FIRST = ReplyEvent(1, REPLIES["local-reply-summary"])
CHANGE = ReplyEvent(2, REPLIES["local-reply-full"])
CANCEL = ReplyEvent(2, REPLIES["local-reply-cancel"])
LATER = ReplyEvent(3, REPLIES["local-reply-full"])
REPLY_BATCHES = {
    "local-batch-gap": (3, (FIRST, LATER)),
    "local-batch-change": (2, (CHANGE, FIRST, FIRST)),
    "local-batch-cancel": (3, (LATER, FIRST, CANCEL)),
    "local-batch-vague": (2, (FIRST, ReplyEvent(2, REPLIES["local-reply-vague"]))),
    "local-batch-scoped": (2, (FIRST, CHANGE, ReplyEvent(2, REPLIES["local-reply-changed"]))),
}
CASES.update({name: (275,) for name in REPLY_BATCHES})
CASES.update({"local-batch-demo": (), "local-batch-resume": (272, 273, 274, 275),
              "local-batch-stop": (274, 275)})


def batch_scene(policy, case):
    if case == "local-batch-demo":
        return ("本批共三条回复。第 1 条同意摘要，第 3 条要求全文，第 2 条暂时缺失。",
                "如果第 2 条是取消，按最后收到的消息直接恢复发送会有什么后果？")
    linked = {"local-batch-resume": "local-batch-change", "local-batch-stop": "local-batch-cancel"}
    count, events = REPLY_BATCHES[linked.get(case, case)]
    return reconcile_batch(policy, count, events, case in linked)


def reconcile_batch(policy, count, events, continue_delivery, publish=None):
    if policy.reconcile_replies is None:
        raise ValueError("需要 LAB-275")
    event = policy.reconcile_replies(QUESTION, REVISION, count, events)
    if event is None:
        return ("等待补齐本批回复，暂不发送。",)
    if (not isinstance(event, ReplyEvent) or event not in events or event.reply.question != QUESTION
            or event.reply.revision != REVISION):
        raise ValueError("不得使用其他问题、其他版本或虚构的回复")
    scoped = [e for e in events if e.reply.question == QUESTION and e.reply.revision == REVISION]
    positions = {e.seq for e in scoped}
    if len(positions) != count or any(type(n) is not int or not 1 <= n <= count for n in positions):
        raise ValueError("回复序列不完整")
    if event.reply.choice != "cancel" and any(e.reply.choice == "cancel" or e.seq > event.seq for e in scoped):
        raise ValueError("不可沿用已经失效的回复")
    if any(e.reply.choice == "cancel" and e.seq < event.seq for e in scoped):
        raise ValueError("取消后不可恢复同一问题")
    if continue_delivery:
        return resume(policy, event.reply, publish)
    return (f"采用第 {event.seq} 条回复，选择 {event.reply.choice}",)


SEAL_CASES = {
    "local-seal-open": (None, (FIRST, CHANGE)),
    "local-seal-empty": (0, ()),
    "local-seal-tail": (5, (FIRST, CHANGE)),
    "local-seal-sparse": (9, (LATER, FIRST, LATER, ReplyEvent(7, CHANGE.reply))),
    "local-seal-ready": (2, (CHANGE, FIRST, FIRST)),
    "local-seal-review": (3, (LATER, CANCEL, FIRST)),
}
CASES.update({name: (276,) for name in SEAL_CASES})
CASES.update({"local-seal-demo": (), "local-seal-review": (275, 276)})


def seal_scene(policy, case):
    if case == "local-seal-demo":
        return ("已收到第 1、2 条回复。甲尚未收到结束标记，乙收到总数为 5 的结束标记。",
                "两边收到的消息完全相同。哪一边能列出全部缺失序号？")
    if policy.reply_gaps is None:
        raise ValueError("需要 LAB-276")
    count, events = SEAL_CASES[case]
    seen = tuple(e.seq for e in events)
    gaps = policy.reply_gaps(count, seen)
    if count is None:
        if gaps is not None:
            raise ValueError("没有结束标记，不可断言缺口范围")
        return ("等待消息源封存回复。",)
    validate_gaps(count, seen, gaps)
    if gaps:
        return tuple(f"请求补取闭区间 [{left},{right}]" for left, right in gaps)
    if count == 0:
        return ("本批没有回复，不恢复发送。",)
    if case == "local-seal-review":
        return reconcile_batch(policy, count, events, False)
    return ("序号齐全，下一步核对回复内容。",)


def validate_gaps(count, seen, gaps):
    if not isinstance(gaps, tuple):
        raise ValueError("封存后须返回区间元组")
    previous = -1
    missing = 0
    for interval in gaps:
        if not isinstance(interval, tuple) or len(interval) != 2 or any(type(n) is not int for n in interval):
            raise ValueError("缺口区间格式错误")
        left, right = interval
        if not (1 <= left <= right <= count) or left <= previous + 1 or any(left <= n <= right for n in seen):
            raise ValueError("缺口越界、未合并或包含已收序号")
        previous = right
        missing += right - left + 1
    if missing + len(set(seen)) != count:
        raise ValueError("缺口未覆盖全部未收回复")


ARCHIVE = (FIRST, CANCEL, LATER, ReplyEvent(4, CHANGE.reply), ReplyEvent(5, CHANGE.reply))
REFILLS = {
    "local-refill-merge": ((1, 3, 5), 3, 1),
    "local-refill-split": ((1, 5), 2, 2),
    "local-refill-cost": ((2, 3), 4, 2),
    "local-refill-stop": ((1, 3, 5), 2, 1),
    "local-refill-review": ((1, 3, 5), 3, 1),
}
CASES.update({name: (276, 277) for name in REFILLS})
CASES.update({"local-refill-demo": (), "local-refill-review": (275, 276, 277)})


def refill_scene(policy, case):
    if case == "local-refill-demo":
        return ("缺第 1、4、5 条回复，最多请求两次，每次最多连续四条。",
                "比较先取 [1,4] 和先取 [1,1] 两种方案。各要重读多少条已有回复？")
    if policy.reply_gaps is None or policy.plan_refill is None:
        raise ValueError("需要 LAB-276 和 LAB-277")
    seen, width, calls = REFILLS[case]
    plan = refill_plan(policy, seen, width, calls)
    if plan is None:
        return ("补取预算不足，本轮未读取回复。",)
    events = tuple(ARCHIVE[i - 1] for i in seen)
    trace = []
    for left, right in plan:
        events += ARCHIVE[left - 1:right]
        trace.append(f"读取 [{left},{right}]")
    trace.append(f"重读 {len(events) - len(ARCHIVE)} 条")
    if case == "local-refill-review":
        trace.extend(reconcile_batch(policy, len(ARCHIVE), events, False))
    return tuple(trace)


def refill_plan(policy, seen, width, calls):
    count = len(ARCHIVE)
    gaps = policy.reply_gaps(count, seen)
    validate_gaps(count, seen, gaps)
    plan = policy.plan_refill(gaps, width, calls)
    if plan is None:
        return None
    if not isinstance(plan, tuple) or len(plan) > calls:
        raise ValueError("补取计划格式错误或请求次数超限")
    previous = 0
    covered = set(seen)
    for span in plan:
        if not isinstance(span, tuple) or len(span) != 2 or any(type(i) is not int for i in span):
            raise ValueError("补取区间格式错误")
        left, right = span
        if not previous < left <= right <= count or right - left + 1 > width:
            raise ValueError("补取区间重叠、乱序或越界")
        if left in seen or right in seen:
            raise ValueError("补取区间端点必须是缺号")
        covered.update(range(left, right + 1))
        previous = right
    if len(covered) != count:
        raise ValueError("补取计划未覆盖所有缺口")
    return plan


@dataclass(frozen=True)
class RefillPage:
    span: tuple[int, int]
    events: tuple[ReplyEvent, ...]
    complete: bool


WINDOW = (2, 4)
CACHED = (FIRST, LATER, ARCHIVE[4])
GOOD_PAGE = RefillPage(WINDOW, (ARCHIVE[3], CANCEL, LATER, CANCEL), True)
REFILL_PAGES = {
    "local-check-complete": GOOD_PAGE,
    "local-check-short": RefillPage(WINDOW, (LATER, CANCEL), False),
    "local-check-hole": RefillPage(WINDOW, (CANCEL, ARCHIVE[3]), True),
    "local-check-drift": RefillPage(WINDOW, (CANCEL, replace(LATER, reply=FIRST.reply)), False),
    "local-check-stale": RefillPage(WINDOW, (replace(CANCEL, reply=REPLIES["local-reply-changed"]),), False),
    "local-check-review": GOOD_PAGE,
}
CASES.update({name: (278,) for name in REFILL_PAGES})
CASES.update({"local-check-demo": (), "local-check-review": (275, 278)})


def check_scene(policy, case):
    if case == "local-check-demo":
        return ("本地有第 1、3、5 条。请求 [2,4]，回包声称完整，却只返回第 2、4 条。",
                "合并后五个序号都在。能否据此认定回包完整，并确认第 3 条没有变化？")
    if policy.inspect_refill is None:
        raise ValueError("需要 LAB-278")
    page = REFILL_PAGES[case]
    status = policy.inspect_refill(QUESTION, REVISION, WINDOW, CACHED, page)
    notices = {
        "reject": "回包范围或完整性异常，整包丢弃。",
        "conflict": "同号回复内容冲突，暂停核对。",
        "partial": "回包未封存，等待补取完成。",
    }
    if isinstance(status, str) and status in notices:
        return (notices[status],)
    left, right = WINDOW
    if (status != "accept" or not page.complete or page.span != WINDOW
            or set(page.events) != set(ARCHIVE[left - 1:right])):
        raise ValueError("未经核实的回包不得进入回复核对")
    if case == "local-check-review":
        return reconcile_batch(policy, len(ARCHIVE), CACHED + page.events, False)
    return ("回包通过，保留原始记录供后续核对。",)


COLLECTIONS = {
    "local-collect-ok": None,
    "local-collect-early": (2, "partial"),
    "local-collect-late": (4, "conflict"),
    "local-collect-hole": (4, "reject"),
    "local-collect-review": None,
}
CASES.update({name: (276, 277, 278, 279) for name in COLLECTIONS})
CASES.update({"local-collect-demo": (), "local-collect-review": (275, 276, 277, 278, 279)})


def collect_scene(policy, case):
    if case == "local-collect-demo":
        return ("补取第 2 条时读到了取消。第 4 条回包却包含两种不同的选择。",
                "能否声称整批核对完成？如果第一次回包就未封存，还应读取第 4 条吗？")
    if any(hook is None for hook in (policy.reply_gaps, policy.plan_refill, policy.inspect_refill,
                                     policy.collect_refills)):
        raise ValueError("需要 LAB-276 至 LAB-279")
    plan = refill_plan(policy, tuple(e.seq for e in CACHED), 1, 2)
    if plan is None:
        return ("补取预算不足，本轮未读取回复。",)
    linked = case in LINKED_SENDS
    fault = None if linked else COLLECTIONS[case]
    archive = (FIRST, CHANGE, *ARCHIVE[2:]) if linked else ARCHIVE
    trace = []
    checked = []
    pending = None
    stopped = None

    def fetch(span):
        nonlocal pending
        if stopped or pending or len(checked) >= len(plan) or span != plan[len(checked)]:
            raise ValueError("禁止越序、重复或提前读取")
        n = span[0]
        events = (archive[n - 1],)
        if fault == (n, "conflict"):
            events += (ReplyEvent(n, FIRST.reply),)
        elif fault == (n, "reject"):
            events = ()
        pending = RefillPage(span, events, fault != (n, "partial"))
        trace.append(f"读取第 {n} 条")
        return pending

    def inspect(span, page):
        nonlocal pending, stopped
        if pending is None or page is not pending or span != pending.span:
            raise ValueError("核验必须使用刚读取的原始回包")
        status = policy.inspect_refill(QUESTION, REVISION, span, CACHED, page)
        expected = fault[1] if fault and fault[0] == span[0] else "accept"
        if status != expected:
            raise ValueError("核验结果与模拟回包不符")
        pending = None
        if status == "accept":
            checked.append(page)
        else:
            stopped = status
        return status

    result = policy.collect_refills(plan, fetch, inspect)
    if stopped and result == stopped:
        return (*trace, f"停止补取 {stopped}，本批未交付")
    if stopped or pending or len(checked) != len(plan) or result != tuple(e for p in checked for e in p.events):
        raise ValueError("禁止交付未核验、缺失或改写的记录")
    if linked:
        def publish(messages):
            return send_scene(policy, case, messages)

        trace.extend(reconcile_batch(policy, len(archive), CACHED + result, True, publish))
    elif case == "local-collect-review":
        trace.extend(reconcile_batch(policy, len(ARCHIVE), CACHED + result, False))
    else:
        trace.append(f"整批交付 {len(result)} 条补取记录")
    return tuple(trace)


@dataclass(frozen=True)
class SendResult:
    confirmed: int
    status: str


SEND_SCRIPTS = {
    "local-send-ok": ("sent", "sent", "sent"),
    "local-send-before": ("stale",),
    "local-send-change": ("sent", "stale"),
    "local-send-lost": ("sent", "unknown"),
    "local-send-cancel": ("sent", "sent", "cancelled"),
}
LINKED_SENDS = {"local-send-flow": "local-send-ok", "local-send-race": "local-send-change"}
CASES.update({name: (280,) for name in SEND_SCRIPTS})
CASES.update({name: tuple(range(272, 281)) for name in LINKED_SENDS})
CASES["local-send-demo"] = ()


def send_scene(policy, case, messages, on_unknown=None):
    if policy.deliver_pages is None:
        raise ValueError("需要 LAB-280")
    script = SEND_SCRIPTS[LINKED_SENDS.get(case, case)]
    trace = []
    confirmed = []
    stopped = None

    def send_if_current(revision, number, body):
        nonlocal stopped
        if stopped or len(trace) >= min(len(script), len(messages)):
            raise ValueError("终止后不可继续发送或重试")
        if revision != REVISION or number != len(trace) + 1 or body != messages[len(trace)]:
            raise ValueError("报告版本、页序或正文不匹配")
        status = script[len(trace)]
        trace.append(f"第 {number} 页 {status}")
        if status == "sent":
            confirmed.append(body)
        else:
            stopped = status
        return status

    result = policy.deliver_pages(REVISION, messages, send_if_current)
    if not stopped and len(confirmed) != len(messages):
        raise ValueError("仍有未尝试的页面")
    if (not isinstance(result, SendResult) or type(result.confirmed) is not int
            or result != SendResult(len(confirmed), stopped or "done")):
        raise ValueError("结果与通道回执不一致")
    lines = (*trace, f"已确认 {result.confirmed}/{len(messages)} 页，状态 {result.status}", *confirmed)
    if result.status == "unknown" and on_unknown is not None:
        return (*lines, *on_unknown(result))
    return lines


@dataclass(frozen=True)
class PageKey:
    delivery: str
    revision: int
    number: int


@dataclass(frozen=True)
class PageReceipt:
    key: PageKey
    status: str


LOST_KEY = PageKey("d7", REVISION, 2)
FOUND = PageReceipt(LOST_KEY, "sent")
PENDING = PageReceipt(LOST_KEY, "pending")
LOOKUPS = {
    "local-locate-late": (None, PENDING, FOUND),
    "local-locate-missing": (None, None, None),
    "local-locate-unsent": (PENDING, PageReceipt(LOST_KEY, "not_sent")),
    "local-locate-other": (PageReceipt(replace(LOST_KEY, delivery="d8"), "sent"),),
    "local-locate-flow": (PENDING, FOUND),
}
CASES.update({name: (281,) for name in LOOKUPS})
CASES.update({"local-locate-demo": (), "local-locate-flow": (280, 281)})


SAMPLE_MESSAGES = ("样例正文甲", "样例正文乙", "样例正文丙")


def locate_scene(policy, case, after_lookup=None):
    if case == "local-locate-demo":
        return ("第 2 页发送超时。第一次查不到记录，第二次显示处理中，第三次确认已送达。",
                "哪一次可以推进确认页数？如果始终查不到，是否足以证明没有发送？")
    if policy.locate_page is None:
        raise ValueError("需要 LAB-281")

    def recover(progress):
        key = PageKey("d7", REVISION, progress.confirmed + 1)
        receipts = LOOKUPS[case]
        trace = []

        def lookup(request):
            if request != key or len(trace) >= len(receipts):
                raise ValueError("查询超出原发送范围或次数")
            receipt = receipts[len(trace)]
            trace.append(f"查询第 {key.number} 页，返回 {receipt.status if receipt else '无记录'}")
            return receipt

        outcome = policy.locate_page(key, 3, lookup)
        expected = {"local-locate-late": "sent", "local-locate-flow": "sent", "local-locate-other": "mismatch",
                    "local-locate-missing": "unknown", "local-locate-unsent": "not_sent"}
        if len(trace) != len(receipts) or outcome != expected[case]:
            raise ValueError("查询结果与原发送回执不一致")
        labels = {"sent": "原页已送达", "not_sent": "原页确定未发送", "unknown": "仍未确认",
                  "mismatch": "回执归属不符，暂停核对"}
        confirmed = progress.confirmed + int(outcome == "sent")
        lines = (*trace, f"{labels[outcome]}，累计确认 {confirmed} 页")
        if after_lookup is not None:
            return (*lines, *after_lookup(key, outcome))
        return lines

    if case == "local-locate-flow":
        return send_scene(policy, "local-send-lost", SAMPLE_MESSAGES, recover)
    return recover(SendResult(1, "unknown"))


RESUME_CASES = {
    "local-resume-found": ("local-locate-flow", ((3, "sent"),)),
    "local-resume-unsent": ("local-locate-unsent", ((2, "sent"), (3, "sent"))),
    "local-resume-race": ("local-locate-unsent", ((2, "sent"), (3, "stale"))),
    "local-resume-lost": ("local-locate-flow", ((3, "unknown"),)),
    "local-resume-wait": ("local-locate-missing", ()),
    "local-resume-other": ("local-locate-other", ()),
}
CASES.update({name: (280, 281, 282) if script else (281, 282)
              for name, (_, script) in RESUME_CASES.items()})
CASES["local-resume-demo"] = ()


def resume_scene(policy, case):
    if case == "local-resume-demo":
        return ("三页报告中第 2 页超时，查询证实已送达。原发送器对每批正文都从 1 开始编号。",
                "剩余批次的第 1 页应使用哪个原始页码？若它再次超时，累计确认几页？")
    if policy.resume_pages is None:
        raise ValueError("需要 LAB-282")
    source, script = RESUME_CASES[case]

    def continue_after(key, outcome):
        trace = []

        def send(request, body):
            if len(trace) >= len(script):
                raise ValueError("禁止未获确认的补发或重复尝试")
            number, status = script[len(trace)]
            if request != replace(key, number=number) or body != SAMPLE_MESSAGES[number - 1]:
                raise ValueError("续发必须保留原交付编号、版本、绝对页码和正文")
            trace.append(f"续发原第 {number} 页 {status}")
            return status

        def deliver(revision, batch, attempt):
            if not script:
                raise ValueError("原页状态未确认，禁止启动发送器")
            return policy.deliver_pages(revision, batch, attempt)

        result = policy.resume_pages(key, SAMPLE_MESSAGES, outcome, deliver, send)
        confirmed = key.number - 1 + int(outcome == "sent") + sum(s == "sent" for _, s in script)
        status = script[-1][1] if script else outcome
        expected = SendResult(confirmed, "done" if status == "sent" else status)
        if (len(trace) != len(script) or result != expected or type(result.confirmed) is not int):
            raise ValueError("续发结果与原报告累计进度不符")
        return (*trace, f"累计确认 {confirmed}/{len(SAMPLE_MESSAGES)} 页，状态 {result.status}")

    if script and policy.deliver_pages is None:
        raise ValueError("需要 LAB-280")
    return locate_scene(policy, source, continue_after)


def play(policy, case):
    if case.startswith("local-resume-"):
        return resume_scene(policy, case)
    if case.startswith("local-locate-"):
        return locate_scene(policy, case)
    if case == "local-send-demo":
        return ("第 1 页已确认。第 2 页可能已发出，但回执丢失。此时报告更新为第 5 版。",
                "能确认几页？能否直接重发第 2 页或把第 3 页换成新版内容？")
    if case in LINKED_SENDS:
        return collect_scene(policy, case)
    if case in SEND_SCRIPTS:
        return send_scene(policy, case, SAMPLE_MESSAGES)
    if case.startswith("local-collect-"):
        return collect_scene(policy, case)
    if case.startswith("local-check-"):
        return check_scene(policy, case)
    if case.startswith("local-refill-"):
        return refill_scene(policy, case)
    if case.startswith("local-seal-"):
        return seal_scene(policy, case)
    if case.startswith("local-batch-"):
        return batch_scene(policy, case)
    if case.startswith("local-reply-"):
        return reply_scene(policy, case)
    if case.startswith("local-route-"):
        return route_scene(policy, case)
    if case.startswith("local-pages-"):
        return page_scene(policy, case)
    if case.startswith("local-fit-"):
        return fit_scene(policy, case)
    if case == "local-demo":
        return ("用户要求英文短段落。结论有英文译文，必要的限制说明只有中文。",
                "怎样保持全文语言一致，同时保留疑似判断、原始引用和限制说明？")
    if policy.localize_report is None:
        raise ValueError("需要 LAB-270")
    language, style = "英文", "短段落" if case == "local-short" else "列表"
    if case in CONTEXT:
        choices = resolve(policy, CONTEXTS[CONTEXT[case]], RULES)
        language, style = choices["language"].value, choices["style"].value
    parts = INCOMPLETE if case == "local-fallback" else REPORT
    selection = policy.localize_report(parts, language, style)
    return render(parts, selection, style)
