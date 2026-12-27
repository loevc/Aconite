from unittest import TestCase
from unittest.mock import Mock

from .privacy import MODEL, PUBLIC, play
from .runtime import Policies


class PrivacyTests(TestCase):
    def test_claim_receives_only_projected_data(self):
        policy = Policies(expose=Mock(return_value=("service", "code")),
                          aliases=Mock(return_value=(0, 1, 0)), evidence=Mock(return_value=True))
        self.assertEqual(play(policy, "claim-local"), ("U1 本批事件 FULL、ALERT [1,3]",))
        rows, claim = policy.evidence.call_args.args
        self.assertEqual(claim.positions, (1, 3))
        self.assertTrue(all(set(row) == {"code", "actor", "service"} for row in rows))
        self.assertNotIn("fixture-", str(rows))

    def test_claim_rejection_is_generic(self):
        policy = Policies(expose=Mock(return_value=("service", "code")),
                          aliases=Mock(return_value=(0, 1, 0)), evidence=Mock(return_value=False))
        for case in ("claim-mixed", "claim-repeat"):
            self.assertEqual(play(policy, case), ("claim=rejected",))
        policy.evidence.return_value = True
        with self.assertRaises(ValueError):
            play(policy, "claim-repeat")

    def test_aliases_are_local_and_missing_is_omitted(self):
        policy = Policies(expose=Mock(return_value=("service", "code")),
                          aliases=Mock(side_effect=[(0, 1, 0), (0, 1, None)]))
        first = play(policy, "alias-first")
        second = play(policy, "alias-next")
        self.assertIn("U1", first[2])
        self.assertIn("U1", second[0])
        self.assertNotIn("actor", second[2])
        for raw in ("fixture-", "synthetic-private-note", "private-debug"):
            self.assertNotIn(raw, str(first + second))

    def test_invalid_alias_rejected_without_echo(self):
        for labels in ((0, 0, 0), (True, 1, 0), ("fixture-A", 1, 0), (2, 1, 2)):
            with self.assertRaisesRegex(ValueError, "^别名引用无效$"):
                play(Policies(expose=Mock(return_value=()), aliases=Mock(return_value=labels)), "alias-first")

    def test_only_keys_reach_selector(self):
        policy = Policies(expose=Mock(return_value=("service", "code")))
        self.assertEqual(play(policy, "view-model"), ("visible={'service': 'api', 'code': 'FULL'}",))
        policy.expose.assert_called_once_with(("service", "minute", "code", "account", "note", "internal"),
                                              PUBLIC, MODEL)

    def test_unapproved_or_unrequested_keys_are_rejected(self):
        for keys in (("account",), ("minute",), ("code", "code"), ("other",)):
            with self.assertRaisesRegex(ValueError, "字段"):
                play(Policies(expose=Mock(return_value=keys)), "view-model")
