# 第16周 · 技能发现与按需加载

技能表达完成任务的方法，工具提供执行动作的能力。把第三周的发现与授权、第四周的依赖图和第六周的版本管理组合起来。本地目录由应用传入，未跨仓库访问或加载外部脚本。

## Day 106 · ACN-106 技能清单

[skills.py](../../src/aconite/skills.py) · `Skill`

技能记录目标、触发提示、所需能力和步骤。声明与执行器分开，模型只能读取指导文本，不能在加载时运行任意脚本。

## Day 107 · ACN-107 审核登记

[skills.py](../../src/aconite/skills.py) · `register`

审核绑定完整不可变快照，不能只核对名字。发布者在相同版本下替换步骤时，旧审核不应继续有效。

## Day 108 · ACN-108 元数据发现

[skills.py](../../src/aconite/skills.py) · `discover`

候选发现只返回摘要与版本。关键词匹配是简单路由，漏召回时允许调用方修改查询，不能自动扩大可见范围。

## Day 109 · ACN-109 依赖版本

[skills.py](../../src/aconite/skills.py) · `resolve`

按固定版本展开依赖并检查所有下游技能。限制数量以约束递归引入的成本，循环依赖在生成步骤前拒绝。

## Day 110 · ACN-110 权限预检

[skills.py](../../src/aconite/skills.py) · `missing`

主技能所需权限可能少于依赖。合并后与当前任务能力做差集，结果仅供解释，不能代替每次执行时的实时授权。

## Day 111 · ACN-111 延迟加载

[skills.py](../../src/aconite/skills.py) · `instructions`

按依赖顺序加载全文。不能只截取前几步，因为最后一步可能约束写入或要求人工复核。

## Day 112 · ACN-112 激活记录

[skills.py](../../src/aconite/skills.py) · `activate`

返回解析后的版本集合，避免复盘时误读最新版。调用方仍须把步骤当成参考材料，不允许技能覆盖系统策略。
