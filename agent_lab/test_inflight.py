import unittest
from unittest.mock import Mock

from .inflight import Actions, HEAD, NEW, OLD, PAIR, TAIL, Response, play
from .runtime import Policies
from .scope_history import FULL, HISTORIES, LIMITED, LOG, STATUS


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

    def test_old_and_unknown_bytes_never_reach_decoder(self):
        join = Mock(side_effect=[Response("ready", "连接超时"), Response("pending")])
        policy = Policies(grant_epochs=Mock(return_value={LOG: 3}),
                          flight_actions=Mock(return_value=Actions((NEW.key,), (), (OLD.key,))),
                          join_response=join)
        self.assertEqual(play(policy, "parts-late"), ("log-3 ready 连接超时",))
        join.assert_called_once_with((TAIL, HEAD, HEAD), 12)
        self.assertEqual(play(policy, "parts-foreign"), ("log-3 pending",))
        join.assert_called_with((), 12)

    def test_partial_text_is_rejected(self):
        policy = Policies(grant_epochs=Mock(return_value={LOG: 3}),
                          flight_actions=Mock(return_value=Actions((NEW.key,), (), (OLD.key,))),
                          join_response=Mock(return_value=Response("pending", "partial")))
        with self.assertRaisesRegex(ValueError, "正文"):
            play(policy, "parts-gap")

    def test_publish_rechecks_metadata_without_passing_text(self):
        grants = Mock(side_effect=[{LOG: 3, STATUS: 1}, {LOG: 5, STATUS: 1}])
        release = Mock(return_value=("status-1",))
        policy = Policies(grant_epochs=grants, release_keys=release,
                          flight_actions=Mock(return_value=Actions(("status-1", NEW.key), (), (OLD.key,))),
                          join_response=Mock(side_effect=[Response("ready", "running"), Response("ready", "private")]))
        self.assertEqual(play(policy, "publish-back"), ("status-1: running",))
        self.assertEqual(grants.call_args.args[1], HISTORIES["grant-back"] + (LIMITED, FULL))
        release.assert_called_once_with((PAIR[1], NEW), {"status-1": "ready", NEW.key: "ready"},
                                        {LOG: 5, STATUS: 1})

    def test_stale_selection_cannot_publish(self):
        for case in ("publish-narrow", "publish-retry", "publish-back"):
            active = {STATUS: 1, LOG: 3}
            # 故意让上游漏掉发布前曾撤销日志的事实。
            final = {STATUS: 1} if case == "publish-narrow" else active
            keep = ("status-1", NEW.key) + (("log-3b",) if case == "publish-retry" else ())
            policy = Policies(grant_epochs=Mock(side_effect=[active, final]),
                              flight_actions=Mock(return_value=Actions(keep, (), (OLD.key,))),
                              join_response=Mock(side_effect=[Response("ready", "running"),
                                                             Response("ready", "private"), Response("pending")]),
                              release_keys=Mock(return_value=(NEW.key,)))
            with self.assertRaisesRegex(ValueError, "禁止发布"):
                play(policy, case)
