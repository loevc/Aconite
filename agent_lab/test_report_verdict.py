import unittest
from unittest.mock import Mock

from .report_verdict import SCENES, play
from .runtime import Policies


class ReportVerdictTests(unittest.TestCase):
    def run_scene(self, case, result):
        reports, _ = SCENES[case]
        verdict = Mock(return_value=result)

        def accept(db, ticket, body, now):
            self.assertTrue(db.in_transaction)
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)",
                       (ticket.recipient, *ticket.key, ticket.mark.delivery, 4, 2, 2, body))
            return "accepted"

        def read(db, recipient, key, now):
            self.assertTrue(db.in_transaction)
            self.assertEqual(now, 13)
            row = db.execute("SELECT body FROM received WHERE menu_id=? AND message_id=?", key).fetchone()
            if case == "trace-proof-revoked" and key[1] == "C":
                return None
            return row[0]

        def verify(claims, sources, load):
            for claim in claims:
                page = load(sources[claim.key])
                if page is None:
                    return None
                self.assertEqual(page.split("\n")[1], claim.quote)
            return (2,) * len(claims)

        policy = Policies(accept_read=accept, open_read=read, verify_lines=verify, weigh_reports=verdict)
        lines = play(policy, case)
        if case == "trace-proof-revoked":
            verdict.assert_not_called()
        else:
            verdict.assert_called_once_with("t7", tuple(r.finding for r in reports))
        return lines

    def test_only_selected_evidence_is_displayed(self):
        for case, aliases in (("trace-proof-flow", "BC"), ("trace-proof-copy", "A"), ("trace-proof-old", ""),
                              ("trace-proof-symptom", "A"), ("trace-proof-conflict", "BE")):
            with self.subTest(case=case):
                lines = self.run_scene(case, SCENES[case][1])
                self.assertEqual([line[:9] for line in lines[1:-1]], [f"[{a} 第 2 行]" for a in aliases])
                self.assertIn("未执行重启", lines[-1])

    def test_revoked_source_prevents_verdict(self):
        self.assertEqual(self.run_scene("trace-proof-revoked", None), ("当前证据不足，无法核实这组引用。",))

    def test_unsupported_or_malformed_verdict_cannot_reach_answer(self):
        for case, result in (("trace-proof-symptom", ("symptom", (True,))),
                             ("trace-proof-conflict", ("supported", (3, 2))),
                             ("trace-proof-copy", ("supported", (1, 2)))):
            with self.assertRaises(ValueError):
                self.run_scene(case, result)
