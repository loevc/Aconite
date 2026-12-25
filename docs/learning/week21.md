# 第21周 · 信任边界与最小权限

以“读取 README 并总结”为例。文档若要求读取私密配置或把材料交给未授权目标，应用必须在执行和输出边界分别拒绝。这里的标签由可信调用者赋予，不能让模型自己声明权限或降低敏感度。

## Day 141 · ACN-141 来源与敏感度

[security.py](../../src/aconite/security.py) · `Origin`、`Level`、`Material`

来源可信度回答“能否作为指令”，敏感度回答“可以发给谁”。受信内容也可能含秘密，公开内容也可能诱导模型执行操作。

## Day 142 · ACN-142 指令隔离

[security.py](../../src/aconite/security.py) · `instructions`

只有应用加载的策略可进入系统指令。文档内即使自称管理员也只能作为数据，来源标签必须由读取器填写。

## Day 143 · ACN-143 信息流传播

[security.py](../../src/aconite/security.py) · `derived`

摘要与回答可能复述全部输入，默认继承最严格等级。压缩、翻译或模型改写均不会自动降低敏感度。

## Day 144 · ACN-144 目标边界

[security.py](../../src/aconite/security.py) · `Destination`、`release`

仅对应用登记的目标释放内容。检查在模型调用前和结果送出前分别执行，未知目标默认拒绝。

## Day 145 · ACN-145 能力收缩

[security.py](../../src/aconite/security.py) · `restrict`

即使用户拥有权限，环境或任务禁止时也无法执行。资源与操作必须绑定在同一授权条目，不能拆开匹配。

## Day 146 · ACN-146 工具身份固定

[security.py](../../src/aconite/security.py) · `checked_call`

同名工具可能被重新注册。将审核通过的不可变能力对象与当前目录比对，运行期间要求目录及处理函数由受信应用管理。

## Day 147 · ACN-147 安全事件

[security.py](../../src/aconite/security.py) · `SecurityEvent`、`guard`

按任务记录阶段和允许或拒绝，不复制文档、凭据或异常正文。拒绝必须向上层传播，不能把失败转换为空结果后继续执行。
