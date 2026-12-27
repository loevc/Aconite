from unittest import TestCase
from unittest.mock import Mock

from .privacy import MODEL, PUBLIC, play
from .runtime import Policies


class PrivacyTests(TestCase):
    def test_only_keys_reach_selector(self):
        policy = Policies(expose=Mock(return_value=("service", "code")))
        self.assertEqual(play(policy, "view-model"), ("visible={'service': 'api', 'code': 'FULL'}",))
        policy.expose.assert_called_once_with(("service", "minute", "code", "account", "note", "internal"),
                                              PUBLIC, MODEL)

    def test_unapproved_or_unrequested_keys_are_rejected(self):
        for keys in (("account",), ("minute",), ("code", "code"), ("other",)):
            with self.assertRaisesRegex(ValueError, "字段"):
                play(Policies(expose=Mock(return_value=keys)), "view-model")
