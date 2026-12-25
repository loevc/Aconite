# 第1周 · 推理与行动

## Day 1 · ACN-001 读取一次推理的成本

[llm/response.py](../../src/aconite/llm/response.py) · 分开服务端总耗时、生成速度与客户端等待时间。

沿用 ff7d0ae 的 chat(prompt)。客户端用单调时钟包住 HTTP 往返，服务端 total_duration 可能还包括加载和 Prefill。只有 eval_duration 才能配合输出 Token 算 Decode 速度。统计缺失保留 None，计时为零不做除法。单次非流式响应无法测出首个 Token 到达时间。
