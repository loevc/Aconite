"""LAB-212 执行一次已到期的巡检。

本题按时唤醒，wake.minute 就是当前时间。缓存中的预测和采样时刻成对存在。
review 只调用一次 assess(cached, sampled)，保留原采样时刻，过期由评估器处理。
sample 只调用一次 sample()。若它返回 None，只调用一次 on_failure()；
若得到 Horizon，则只调用一次 assess(新预测, 当前时间)。Horizon(None, None) 也是有效预测。
原样返回对应回调的 Step，不在本轮递归处理新定时器。未知动作抛 ValueError，
回调异常原样传播。成功评估由框架清零失败次数。

提示：类比 Go select 的单次事件处理。采样失败后若继续拿旧值做恢复确认会怎样？
复盘：哪些返回值需要等到下一轮才能观察到效果？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .disk_alarm import Alarm, SAFE, STEADY, Wake
from .disk_horizon import Horizon
from .patrol import Step

HOOK = "patrol_step"


def solve(wake: Wake, cached: Horizon, sampled: int, sample: Callable[[], Horizon | None],
          assess: Callable[[Horizon, int], Step], on_failure: Callable[[], Step]) -> Step:
    raise NotImplementedError("TODO LAB-212")


def check():
    unused = Mock(side_effect=AssertionError)
    result = Step(Alarm(), 0, Wake(18, "sample"), "none")
    assess = Mock(return_value=result)
    assert solve(Wake(18, "review"), STEADY, 12, unused, assess, unused) is result
    assess.assert_called_once_with(STEADY, 12)
    read = Mock(return_value=SAFE)
    assess = Mock(return_value=result)
    assert solve(Wake(15, "sample"), STEADY, 12, read, assess, unused) is result
    read.assert_called_once_with()
    assess.assert_called_once_with(SAFE, 15)
    read = Mock(return_value=None)
    failure = Mock(return_value=result)
    assert solve(Wake(15, "sample"), STEADY, 12, read, unused, failure) is result
    read.assert_called_once_with()
    failure.assert_called_once_with()
    try:
        solve(Wake(15, "other"), STEADY, 12, unused, unused, unused)
    except ValueError:
        return
    raise AssertionError("未知动作")
