# 第12周 · 隔离的执行环境

本周手写虚拟工作区与终端解释器。以阅读、修改、预览和交接一份文档为线索。它只处理调用方提供的字符串，不创建真实进程，也不提供操作系统级沙箱。

## Day 78 · ACN-078 虚拟路径

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `relative`

只接受显式相对路径，禁止父目录、驱动器和空段。这里使用内存映射，不能把同一规则直接当作真实文件系统的防护。

## Day 79 · ACN-079 工作区视图

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `Workspace`

只复制获准材料。工作区持有独立的字符串字典，写入草稿不影响原项目，也不会获得真实主机的访问能力。

## Day 80 · ACN-080 写入策略

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `edit`

读权限不包含写权限。写入前对完整文件检查大小，防止一次生成的大文本挤占后续处理空间。

## Day 81 · ACN-081 文件差异

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `changes`

用原始快照而非上一次修改作为比较基准。保留换行以发现末尾差异，展示结果只用于阅读。

## Day 82 · ACN-082 受限终端

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `command`

用命令名和参数代替 shell 字符串。只解释内存中的列举、读取、差异三个动词，任何其他请求都拒绝。

## Day 83 · ACN-083 输出外置

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `Session`

返回有限预览和位置标识，后续按需读取。编号不能跨会话访问，停止会话后应释放完整输出。

## Day 84 · ACN-084 结束与交接

[runtime/harness.py](../../src/aconite/runtime/harness.py) · `finish`

清理输出并返回可审阅的差异。关闭会话不表示授权写入主机，真实执行器还需要操作系统隔离和资源限制。
