"""通过固定回调验证流式协议的各个边界。"""

import unittest
from unittest.mock import Mock

from .runtime import Policies
from .streaming import CASES, END, TEXT, WIRE, Frame, parse_frame, play, run_stream


class StreamTest(unittest.TestCase):
    def test_deadline_spans_multiple_model_turns(self):
        timing = Mock(side_effect=["read", "read", "read", "cancel"])
        policy = Policies(deadline=timing, bound=lambda source, *_: source,
                          frames=lambda source, _: tuple(source), assemble=Mock(return_value="first"),
                          decode=Mock(return_value="status"))
        result = run_stream(policy, CASES["cancel"])
        self.assertEqual(timing.call_args_list[2].args, (4, 7, 10, 5, 10))
        self.assertEqual(timing.call_args_list[3].args, (7, 10, 10, 5, 10))
        self.assertEqual(result.result, "读取终止 cancel")
        self.assertEqual(result.attempts, ["status"])
        policy.decode.assert_called_once_with("first")

    def test_idle_stops_before_reading_next_turn(self):
        timing = Mock(side_effect=["read", "idle"])
        policy = Policies(deadline=timing, bound=lambda source, *_: source,
                          frames=lambda source, _: tuple(source), assemble=Mock(), decode=Mock())
        result = run_stream(policy, CASES["idle"])
        self.assertEqual(result.result, "读取终止 idle")
        self.assertEqual(result.attempts, [])
        policy.assemble.assert_not_called()

    def test_interrupted_turn_preserves_previous_observation(self):
        policy = Policies(bound=Mock(side_effect=[iter(()), iter(())]), frames=Mock(return_value=()),
                          assemble=Mock(side_effect=["first", ValueError()]),
                          decode=Mock(return_value="status"))
        result = run_stream(policy, CASES["lost"])
        policy.decode.assert_called_once_with("first")
        self.assertEqual(result.attempts, ["status"])
        self.assertEqual(result.events[0].value, "stopped")
        self.assertEqual((result.result, result.steps), ("模型回合无效", 2))
        self.assertEqual(policy.bound.call_count, 2)
        self.assertEqual(policy.bound.call_args.args[1:], (1024, 8))

    def test_ingress_rejection_stops_before_action(self):
        for name in ("flood", "oversize"):
            def refused():
                raise ValueError("over budget")
                yield

            policy = Policies(bound=Mock(return_value=refused()), frames=lambda source, _: tuple(source),
                              assemble=Mock(), decode=Mock())
            result = run_stream(policy, CASES[name])
            self.assertEqual(result.attempts, [])
            policy.assemble.assert_not_called()
            policy.decode.assert_not_called()

    def test_stream_dispatch_checks_authorization(self):
        policy = Policies(bound=Mock(), frames=Mock(return_value=()), assemble=Mock(return_value="ok"),
                          decode=Mock(return_value="logs"), allow=Mock(return_value=False))
        result = run_stream(policy, CASES["stream"])
        self.assertEqual(result.result, "策略拒绝")
        self.assertEqual(result.attempts, [])
        policy.bound.assert_called_once()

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
