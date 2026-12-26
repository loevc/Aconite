"""通过固定回调验证流式协议的各个边界。"""

import unittest
from unittest.mock import Mock

from .runtime import Policies
from .streaming import CASES, END, TEXT, WIRE, Frame, parse_frame, play


class StreamTest(unittest.TestCase):
    def test_frame_schema(self):
        self.assertEqual(parse_frame(TEXT), Frame("delta", "查状态"))
        for raw in ('{}', '[]', '{"delta":"x","delta":"y"}', '{"done":true}',
                    '{"delta":"x","done":"stop"}', '{"delta":{"a":"b"}}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_frame(raw)

    def test_assembler_receives_typed_frames(self):
        policy = Policies(frames=Mock(return_value=(TEXT, END)), assemble=Mock(return_value="ok"))
        self.assertEqual(play(policy, CASES["complete"]), ("待解码文本 ok",))
        frames, cap = policy.assemble.call_args.args
        self.assertEqual(tuple(frames), (Frame("delta", "查状态"), Frame("done", "stop")))
        self.assertEqual(cap, 512)

    def test_failed_assembly_never_calls_decoder(self):
        policy = Policies(frames=Mock(return_value=(TEXT,)), assemble=Mock(side_effect=ValueError),
                          decode=Mock())
        self.assertEqual(play(policy, CASES["disconnect"]), ("拒绝异常生成结果",))
        policy.decode.assert_not_called()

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
