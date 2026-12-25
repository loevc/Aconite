# 第6周 · 提示词工程

从一次性字符串过渡到可追溯发布。比较模板版本、线上指针和实际请求三个概念。模板仅来自可信作者，任务数据保持在用户角色。

## Day 36 · ACN-036 模板快照

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `Prompt`

为每份指令保存名称、递增版本与变更理由。冻结快照避免回看旧轨迹时意外读到新指令，修改需创建新版本。

## Day 37 · ACN-037 模板变量

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `variables`

从美元占位符提取变量，用双美元符号表达字面量。占位符解析发生在渲染前，避免缺失配置到在线调用才暴露。

## Day 38 · ACN-038 严格绑定

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `render`

只绑定受信配置并一次替换。遗漏变量或拼写错误会改变约束，不允许用空字符串静默代替。

## Day 39 · ACN-039 版本仓库

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `Releases`

同名版本只追加。新建候选不改变正在使用的版本，内存仓库仅适用于单进程教学。

## Day 40 · ACN-040 变更审阅

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `changes`

逐行对比指令并展示版本号。新增变量会影响旧配置，即便文字差别很小也需重新核对绑定。

## Day 41 · ACN-041 发布与回退

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `activate`

回退只移动指针，历史继续保留。先用目标配置渲染，再比较预期旧版本，防止基于过期信息发布。

## Day 42 · ACN-042 固定请求版本

[prompts/versions.py](../../src/aconite/prompts/versions.py) · `request`

任务启动时解析一次活动指针。后续步骤复用返回的版本与文本，避免执行中途发生提示漂移。
