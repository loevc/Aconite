import unittest
from unittest.mock import Mock

from .archive_review import ALL, Fact, HITS, LOGS, PAGES, YES, play
from .partial_logs import Gain, HISTORY, Review
from .runtime import Policies


class ArchiveTests(unittest.TestCase):
    def test_only_opened_pages_are_charged(self):
        def script(current, assess, choose, read):
            _, widths = assess(current)
            page = choose(widths)[0]
            read(current, page)
            return "inspect"

        policy = Policies(compatible_states=Mock(return_value=(ALL,)), inspect_history=script,
                          paired_gain=Mock(return_value=Gain(-1, 2, ALL, ALL)),
                          gain_review=Mock(return_value=Review(-1, 2, "inspect")),
                          archive_pages=Mock(return_value=("b", "c")), narrow_states=Mock())
        lines = play(policy, "inspect-early")
        self.assertEqual(lines[-2:], ("page=b balance=2", "result=inspect balance=2"))
        self.assertEqual(policy.narrow_states.call_args.args[2],
                         (YES, Fact("r2", "mirror", False), Fact("r5", "mirror", True),
                          Fact("r6", "mirror", False)))
        self.assertEqual(len(policy.gain_review.call_args.args[0]), 10)

    def test_corrupt_page_contains_opposite_reports(self):
        def script(current, assess, choose, read):
            page = choose({})[0]
            read(current, page)
            return "conflict"

        policy = Policies(compatible_states=Mock(return_value=(ALL,)), inspect_history=script,
                          paired_gain=Mock(), gain_review=Mock(), archive_pages=Mock(return_value=("c",)),
                          narrow_states=Mock(return_value=None))
        self.assertEqual(play(policy, "inspect-clash")[-1], "result=conflict balance=2")
        facts = policy.narrow_states.call_args.args[2]
        self.assertEqual(facts[0].request, facts[-1].request)
        self.assertNotEqual(facts[0].online, facts[-1].online)

    def test_overlapping_records_count_once(self):
        hook = Mock(return_value=("a", "b"))
        self.assertEqual(play(Policies(archive_pages=hook), "pages-complete"),
                         ("pages=a,b requests=6",))
        hook.assert_called_once_with(PAGES, dict.fromkeys(HITS, 3), 4)

    def test_invalid_page_plan_rejected_before_reads(self):
        for keys in (("z",), ("d", "d"), ("b", "a"), ("a", "b")):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                play(Policies(archive_pages=Mock(return_value=keys)), "pages-mixed")

    def test_requests_match_original_counts(self):
        for count, attempts in HISTORY:
            self.assertEqual(list(LOGS.values()).count(attempts), count)
        self.assertEqual(len(LOGS), 10)

    def test_demo_requires_no_policy(self):
        self.assertIn("r9 direct=timeout mirror=ok", play(Policies(), "archive-demo"))

    def test_request_ids_survive_group_expansion(self):
        hook = Mock(return_value=None)
        policy = Policies(compatible_states=Mock(return_value=(ALL,)), narrow_states=hook)
        self.assertEqual(play(policy, "archive-one"), ("conflict",))
        hook.assert_called_once_with(dict.fromkeys(LOGS, (ALL,)), ALL, (YES,))
