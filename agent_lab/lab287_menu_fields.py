"""LAB-287 多份报告同名，追问时需要展示哪些字段？

运行时已排除过期、已读完和无权访问的书签。每项必显 title，所有选项共用一组
附加字段。返回字段名元组，使每项的标题与所选字段值组成的元组互不相同。
service、day、turn 的展示成本依次为 1、1、3。优先最小化总成本，再最小化字段数，
仍相同按 MENU_FIELDS 中的位置元组取字典序最小者。输出也按该顺序排列。
零项、单项或标题本身已能区分时返回空元组。全部字段仍有碰撞时抛 ValueError。
编号只用于用户作答，不能靠编号区分内容。各字段均已规范化，不得修改输入。

提示：类似 Java 后端设计联合唯一键。只有三个候选字段，可枚举字段组合再验证整组。
复盘：为何优先选择能区分最多选项的单个字段，可能让用户看到不必要的阅读历史？
"""

from .page_inbox import MENU_FIELDS, MenuItem

HOOK = "menu_fields"


def solve(items: tuple[MenuItem, ...]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-287")


def check():
    a = MenuItem("诊断", "订单", "周一", 1)
    b = MenuItem("诊断", "库存", "周一", 2)
    c = MenuItem("诊断", "订单", "周二", 3)
    d = MenuItem("诊断", "库存", "周二", 4)
    assert solve(()) == ()
    assert solve((a,)) == ()
    assert solve((a, MenuItem("摘要", "订单", "周一", 1))) == ()
    assert solve((a, d)) == ("service",)
    assert solve((a, c)) == ("day",)
    assert solve((d, a, c, b)) == ("service", "day")
    assert solve((a, MenuItem("诊断", "订单", "周一", 5))) == ("turn",)
    assert solve((a, b, c, MenuItem("诊断", "订单", "周一", 2))) == ("service", "turn")
    assert solve((a, MenuItem("诊断", "库存", "周一", 1), MenuItem("诊断", "订单", "周二", 1),
                  MenuItem("诊断", "订单", "周一", 2))) == MENU_FIELDS
    try:
        solve((a, b, a))
    except ValueError:
        return
    raise AssertionError("完全相同的选项不能靠序号消歧")
