from unittest import TestCase
from unittest.mock import Mock

from .consistency import BATCHES, TOOLS, play
from .runtime import Policies


class ConsistencyTests(TestCase):
    def test_demo_exposes_revision_reuse(self):
        lines = play(Policies(), "read-demo")
        self.assertEqual(len(lines), 8)
        self.assertIn("boot1/7", lines[1])
        self.assertIn("boot2/7", lines[3])
        self.assertTrue(all("boot2/7" in line for line in lines[5:]))

    def test_each_snapshot_reaches_hook(self):
        for case, batch in BATCHES.items():
            hook = Mock(return_value="accept" if case == "read-steady" else "retry")
            self.assertEqual(play(Policies(batch_state=hook), case)[-1], hook.return_value)
            hook.assert_called_once_with(batch, TOOLS)
        with self.assertRaises(ValueError):
            play(Policies(batch_state=Mock(return_value=True)), "read-change")
