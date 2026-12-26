"""通过固定回调验证流式协议的各个边界。"""

import unittest
from unittest.mock import Mock

from .runtime import Policies
from .streaming import CASES, END, TEXT, WIRE, play


class StreamTest(unittest.TestCase):
    def test_pass_original_chunks_once(self):
        frames = Mock(return_value=(TEXT, END))
        lines = play(Policies(frames=frames), CASES["chunks"])
        chunks, cap = frames.call_args.args
        self.assertEqual(tuple(chunks), CASES["chunks"].chunks)
        self.assertEqual(tuple(chunks), ())
        self.assertEqual(cap, 256)
        self.assertEqual(b"".join(CASES["chunks"].chunks), WIRE)
        self.assertEqual(lines, (f"帧 1 {TEXT}", f"帧 2 {END}"))

    def test_partial_line_error_does_not_echo_raw_data(self):
        frames = Mock(side_effect=ValueError("raw data"))
        lines = play(Policies(frames=frames), CASES["partial"])
        self.assertEqual(lines, ("拒绝不完整或非法的字节流",))
