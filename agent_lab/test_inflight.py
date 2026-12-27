import unittest
from unittest.mock import Mock

from .inflight import Actions, NEW, OLD, PAIR, play
from .runtime import Policies
from .scope_history import LOG, STATUS


class InflightTests(unittest.TestCase):
    def test_regrant_preserves_request_identity(self):
        active = {LOG: 3, STATUS: 1}
        hook = Mock(return_value=Actions(("status-1", "log-3"), (), ("log-1",)))
        policy = Policies(grant_epochs=Mock(return_value=active), flight_actions=hook)
        self.assertEqual(play(policy, "flight-back"), ("keep=status-1,log-3", "cancel=-", "drain=log-1"))
        hook.assert_called_once_with(PAIR + (NEW,), active, frozenset((OLD.key,)))

    def test_cancellation_is_not_reissued(self):
        policy = Policies(grant_epochs=Mock(return_value={STATUS: 1}),
                          flight_actions=Mock(return_value=Actions(("status-1",), ("log-1",), ())))
        with self.assertRaisesRegex(ValueError, "重复取消"):
            play(policy, "flight-repeat")
