from unittest import TestCase
from unittest.mock import Mock

from .comparison import Draft
from .mutations import BASE, ORDERS, play
from .runtime import Policies


class MutationTests(TestCase):
    def test_display_resolves_new_positions(self):
        for case, refs in (("permute-mix", (1, 3)), ("permute-reverse", (4, 1))):
            hook = Mock(return_value=Draft(refs, "points", 15))
            self.assertEqual(play(Policies(remap_refs=hook), case),
                             (f"[{refs[0]}] disk=20%", f"[{refs[1]}] disk=35%"))
            hook.assert_called_once_with(BASE, ORDERS[case])

    def test_invalid_positions_do_not_index_from_end(self):
        for refs in ((0, 1), (-1, 1), (1, 7), (True, 2)):
            with self.assertRaises(ValueError):
                play(Policies(remap_refs=Mock(return_value=Draft(refs, "points", 15))), "permute-mix")
