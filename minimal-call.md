# 最小调用案例（完全虚构，仅供接口演示）

## 1. 本案例证明什么

本案例演示如何向 Agent 提供材料、保留 `case_id`、生成两个章节及来源参数表，并显式标出缺失电位窗口和未完成执行状态。它不是正式赛题案例、空白对照、真实实验方案或预写答案。所有样品、参数和文件名中的 Demo 项均为虚构。

## 2. 输入文件

从 Skill 根目录读取以下四个文件：

| 文件 | 内容 |
| --- | --- |
| `assets/example_input/case.json` | 虚构的 `case_id` 和记录状态 |
| `assets/example_input/task.md` | 任务说明与调用约束 |
| `assets/example_input/protocol.md` | 两个完整方法步骤及缺失电位窗口 |
| `assets/example_input/plan.yaml` | 虚构分组、梯度与独立批次数 |

源文件明确标注为方案，不提供实际实验日志或原始结果。因此示意输出只能形成方案性章节，不能称实验已完成，也不能给出性能结论。

## 3. 调用方式

先将完整 Skill 按 [usage-and-methods.md](usage-and-methods.md) 的“加载与调用步骤”加载到 Agent；无需安装第三方依赖。将上述四个输入文件交给 Agent，使用以下请求。实际运行时把 `<SKILL_DIR>` 替换为 Skill 根目录、`<OUTPUT_DIR>` 替换为有权写入的结果目录：

> 请使用 `methods-experiments-writer` 技能，读取 `<SKILL_DIR>/assets/example_input/case.json`、`task.md`、`protocol.md` 和 `plan.yaml`。按照 `SKILL.md` 定义的方法组织和来源规则，在 `<OUTPUT_DIR>/result.json` 写入结构化结果。保留 `case_id`，输出方法章节、实验章节、参数表、缺口、状态和不确定性。输入为方案，因此不得写成实验已完成，不得补造电位窗口。最后运行输出校验脚本，并报告真实的退出码与警告。

`task.md` 中也有一份可单独作为用户输入的请求文本。无需执行材料生成命令或下载资源；Agent 读取的是同目录中实际存在的文件，而不是根据本说明想象材料。

## 4. 预期产物

在指定输出目录产生一个可编辑 UTF-8 文件 `result.json`。本包同时提供一份参考示意：

`assets/output_template.json`

它与虚构输入配套，展示：

- `case_id` 直接来自 `case.json`；
- S1/S2 两步骤各自包含输入、操作、计划输出、判断条件与来源；
- 配方基准、搅拌温度与时间、打印速度、固化波长与时间、改性梯度和独立批次数均有具体来源；
- 电位窗口为空、`source: none`，并进入 `gaps`；
- 输入只是方案，因此 `status: 部分完成`，`uncertainties` 说明未执行状态；
- 不生成实验已完成、材料性能改善或其他无依据结论。

示意输出不是 Agent 在所有案例上应复制的数值模板。真实输入改变时，必须重新提取证据并重写结果。

## 5. 校验与验收

若 Agent 实际生成的文件为 `<OUTPUT_DIR>/result.json`，运行：

```powershell
python <SKILL_DIR>/scripts/validate_output.py <OUTPUT_DIR>/result.json
```

正常应返回 `PASS`、退出码 0；若材料缺口导致 `status` 与列表之间存在需要解释的 WARN，应将 WARN 一并报告。

本包附带的虚构示意输出可用下列关系路径预检：

```powershell
python <SKILL_DIR>/scripts/validate_output.py <SKILL_DIR>/assets/output_template.json
```

除结构校验外，还需逐项检查：

1. 四个输入是否都被读取，输入 `case_id` 是否保留；
2. 方法正文的数值是否全部进入参数表，参数值、单位、组别和原文是否一致；
3. 两个步骤是否保留五字段与来源；
4. 电位窗口和完成状态是否进入 `gaps`，影响与追问是否具体；
5. 未执行方案是否被误写为已完成实验。

按上述步骤即可独立复核“输入 → Agent 调用 → 文件输出 → 结构和来源检查”的完整使用流程。
