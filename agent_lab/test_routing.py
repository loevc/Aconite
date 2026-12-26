from unittest import TestCase
from unittest.mock import Mock

from .routing import MODELS, TOOLS, Balance, Dispatch, Quote, deliver, play
from .runtime import Event, Policies


class RoutingTests(TestCase):
    def test_prompt_size(self):
        policy = Policies(eligible=Mock(side_effect=[("swift", "steady"), ("steady",)]))
        self.assertEqual(play(policy, "model-short")[-1], "eligible=swift,steady")
        policy.eligible.assert_called_with(MODELS, TOOLS, 80, 20)
        self.assertEqual(play(policy, "model-long")[-1], "eligible=steady")
        policy.eligible.assert_called_with(MODELS, TOOLS, 81, 20)

    def test_invalid_candidates(self):
        for names in (("plain",), ("swift",), ("steady", "steady"), ("other",), []):
            with self.assertRaises(ValueError):
                play(Policies(eligible=Mock(return_value=names)), "model-long")

    def test_quote_inputs(self):
        policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                          shortlist=Mock(side_effect=[("steady",), ()]))
        self.assertEqual(play(policy, "model-cheap")[-1], "ranked=steady")
        policy.shortlist.assert_called_with((Quote("swift", 220, 30), Quote("steady", 120, 80)), 120, 80)
        self.assertEqual(play(policy, "model-tight")[-1], "ranked=")

    def test_reject_unaffordable_route(self):
        for ranked in (("plain",), ("swift",), ("steady",)):
            with self.assertRaises(ValueError):
                play(Policies(eligible=Mock(return_value=("swift", "steady")),
                              shortlist=Mock(return_value=ranked)), "model-tight")

    def test_timeout_and_late_billing(self):
        policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                          shortlist=Mock(return_value=("swift", "steady")),
                          balance=Mock(side_effect=[Balance(0, 220, 80), Balance(175, 0, 125)]))
        self.assertEqual(play(policy, "bill-pending")[-1], "spent=0 held=220 available=80")
        policy.balance.assert_called_with(300, {"r1": 220}, ())
        self.assertEqual(play(policy, "bill-late")[-1], "spent=175 held=0 available=125")
        policy.balance.assert_called_with(300, {"r1": 220}, (("r1", 175), ("r1", 175)))

    def test_impossible_balance(self):
        policy = Policies(eligible=Mock(return_value=("swift",)),
                          shortlist=Mock(return_value=("swift",)),
                          balance=Mock(return_value=Balance(0, 220, 300)))
        with self.assertRaisesRegex(ValueError, "守恒"):
            play(policy, "bill-pending")

    def test_retry_requotes_and_accounts_for_both_attempts(self):
        policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                          shortlist=Mock(side_effect=[("swift", "steady"), ("steady",)]),
                          balance=Mock(side_effect=[Balance(175, 0, 125), Balance(275, 0, 25)]),
                          reroute=Mock(return_value="steady"))
        self.assertEqual(play(policy, "switch-ok")[-2:], ("retry=steady", "spent=275 held=0 available=25"))
        self.assertEqual(policy.shortlist.call_args.args[1:], (125, 80))
        policy.reroute.assert_called_once_with("timeout", False, ("swift",), ("steady",))
        policy.balance.assert_called_with(300, {"r1": 220, "r2": 120},
                                          (("r1", 175), ("r1", 175), ("r2", 100)))

    def test_retry_respects_remaining_limits_and_visible_output(self):
        for case, funds, ms, visible, fresh in (
            ("switch-held", Balance(0, 220, 80), 80, False, ()),
            ("switch-late", Balance(175, 0, 125), 79, False, ()),
            ("switch-visible", Balance(175, 0, 125), 80, True, ("steady",)),
        ):
            with self.subTest(case=case):
                policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                                  shortlist=Mock(side_effect=[("swift", "steady"), fresh]),
                                  balance=Mock(return_value=funds), reroute=Mock(return_value=None))
                self.assertEqual(play(policy, case)[-1], "retry=none")
                self.assertEqual(policy.shortlist.call_args.args[1:], (funds.available, ms))
                policy.reroute.assert_called_once_with("timeout", visible, ("swift",), fresh)
                policy.balance.assert_called_once()

    def test_invalid_switch_cannot_create_second_charge(self):
        for case, choice in (("switch-visible", "steady"), ("switch-ok", "plain")):
            policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                              shortlist=Mock(side_effect=[("swift", "steady"), ("steady",)]),
                              balance=Mock(return_value=Balance(175, 0, 125)),
                              reroute=Mock(return_value=choice))
            with self.assertRaisesRegex(ValueError, "切换"):
                play(policy, case)
            policy.balance.assert_called_once()

    def test_backup_response_reaches_runtime_once(self):
        policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                          shortlist=Mock(side_effect=[("swift", "steady"), ("steady",)]),
                          balance=Mock(side_effect=[Balance(175, 0, 125), Balance(275, 0, 25)]),
                          reroute=Mock(return_value="steady"), winner=Mock(return_value=1),
                          accept=Mock(return_value='{"tool":"logs"}'), decode=Mock(return_value="logs"))
        trace = play(policy, "reply-duplicate")
        self.assertEqual(trace[-3:-1], ("reply=r2 index=1", "tools=logs"))
        batch, active = policy.winner.call_args.args
        self.assertEqual((active, [item.request for item in batch]), ("r2", ["r1", "r2", "r2"]))
        self.assertEqual(batch[1], batch[2])
        policy.accept.assert_called_once_with(batch[1].reply, "steady")
        policy.decode.assert_called_once_with('{"tool":"logs"}')

    def test_stale_conflicting_or_cut_responses_skip_decoding(self):
        for case, winner, expected in (
            ("reply-stale", Mock(return_value=None), "reply=missing"),
            ("reply-conflict", Mock(side_effect=ValueError), "reply=conflict"),
            ("reply-cut", Mock(return_value=1), "reply=rejected"),
        ):
            policy = Policies(winner=winner, accept=Mock(side_effect=ValueError), decode=Mock())
            self.assertEqual(deliver(policy, case, "swift", "steady"), (expected,))
            self.assertEqual(policy.accept.call_count, int(case == "reply-cut"))
            policy.decode.assert_not_called()

    def test_invalid_selection_cannot_reach_acceptance(self):
        for case, index in (("reply-duplicate", 0), ("reply-conflict", 0),
                            ("reply-cut", -1), ("reply-cut", True), ("reply-cut", 2)):
            policy = Policies(winner=Mock(return_value=index), accept=Mock(), decode=Mock())
            with self.assertRaises(ValueError):
                deliver(policy, case, "swift", "steady")
            policy.accept.assert_not_called()

    def test_two_batches_share_dispatch_state(self):
        saved = Event("logs", "no space")
        for case, tool, decision, observed, expected in (
            ("again-done", "logs", "reuse", saved, "cached=no space"),
            ("again-unknown", "logs", "reconcile", None, "reconcile"),
            ("again-changed", "status", "conflict", saved, "conflict"),
        ):
            with self.subTest(case=case):
                policy = Policies(winner=Mock(side_effect=[1, 0]),
                                  accept=Mock(side_effect=lambda reply, _: reply.content),
                                  decode=Mock(side_effect=["logs", tool]),
                                  redelivery=Mock(side_effect=["dispatch", decision]))
                trace = deliver(policy, case, "swift", "steady")
                self.assertEqual([s for s in trace if s.startswith("tools=")], ["tools=logs", "tools="])
                self.assertEqual(trace[-1], expected)
                self.assertEqual(policy.redelivery.call_args_list[0].args, ((), "r2", "logs"))
                policy.redelivery.assert_called_with((Dispatch("r2", "logs", observed),), "r2", tool)
                if observed is None:
                    self.assertNotIn("no space", " ".join(trace))

    def test_bad_redelivery_cannot_repeat_or_invent_result(self):
        for action in ("dispatch", "reuse"):
            policy = Policies(winner=Mock(side_effect=[1, 0]), accept=Mock(return_value="raw"),
                              decode=Mock(return_value="logs"),
                              redelivery=Mock(side_effect=["dispatch", action]))
            with self.assertRaisesRegex(ValueError, "重投"):
                deliver(policy, "again-unknown", "swift", "steady")
