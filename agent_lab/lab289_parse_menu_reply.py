"""LAB-289 “选1，改选第二个”和“1或2”都提到两个编号，Agent 该怎样处理？

实现一个有限语法的中文菜单解析器。先对整句调用 strip()，不删除内部空白。
N 只能是单个半角 1–9、全角 １–９ 或中文 一二三四五六七八九。
单项 S 只接受 N、第N个、第N项 三种形式。整句规则如下：

* S 或 选S 返回对应整数。无需判断菜单里有几项，范围核验交给 288。
* 选S，改选S 返回后一个编号，也接受半角逗号。两边均须是合法单项。
* 整句为“取消”或“不看了”返回 cancel。
* 其余一律返回 clarify，包括否定、并列、反问、引用、重复改口及夹带其他指令。

提示：类似 Java Matcher.matches()，整句匹配能避免从否定句中截取肯定指令。
复盘：若先删除所有非数字字符，哪些不同意图会被解析成同一个选择？
"""

HOOK = "parse_menu_reply"


def solve(text: str) -> int | str:
    raise NotImplementedError("TODO LAB-289")


def check():
    for alphabet in ("123456789", "１２３４５６７８９", "一二三四五六七八九"):
        for n, digit in enumerate(alphabet, 1):
            for text in (digit, f"选{digit}", f" 第{digit}个 ", f"选第{digit}项", f"选1，改选第{digit}项"):
                result = solve(text)
                assert type(result) is int and result == n, text
    assert solve("选第九个,改选２") == 2
    assert solve("选三，改选三") == 3
    for text in ("取消", " 不看了\n"):
        assert solve(text) == "cancel", text
    for text in ("", "０", "十", "10", "01", "②", "两", "第 2 个", "选第2", "1或2", "不要选第二项",
                 "选1吗？", "“选1”", "选1，改选2，改选3", "选0，改选2", "1，改选2", "选2，取消",
                 "取消并选1", "选1\n选2", "选1，发送报告", "第1页", "选第二个。"):
        assert solve(text) == "clarify", text
