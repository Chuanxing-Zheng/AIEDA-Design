# 比赛项目说明

## 项目简介

AIEDA 改版助手是面向嘉立创 EDA 专业版的 Codex Agent Skill。它将设计规格转换为可检查的执行步骤，通过本机 CLI 生成双电阻分压器，或在独立工程副本中替换指定的同封装电阻。结果包含原生工程、检查回执和制造文件。

## 目标与验收

| 目标 | 验收依据 |
|---|---|
| 按规格生成分压器 | [设计方法](divider-design.md)及[设计摘要](divider-design-report.json) |
| 核对原生设计与制造输出 | [接口与孔径报告](divider-hole-report.json)、[原生换料报告](native-report.json) |
| 拒绝不一致的制造文件 | [三个独立测试案例](competition.md#三个可运行案例) |

## 模型与运行环境

本项目使用 OpenAI Codex 宿主驱动 Skill 与本机 CLI，原生验证使用嘉立创 EDA 专业版 4.1.128。当前 Codex 对话的宿主元数据记录模型标识 `gpt-6-luna`，推理等级 `high`。该标识属于当前对话配置，历史各次运行的底层模型快照未独立核实。脚本执行确定性的检查与文件操作，暂未验证其他厂商模型。

复现时先按 [README](../README.md) 安装依赖，再执行 [三个测试案例](competition.md#三个可运行案例)。原生操作需本机 EDA、CLI 和有权使用的工程，步骤见 [原生演示](native-demo.md)。

## 展示与边界

[完整演示](competition-demo.mp4)包含编辑器实录及检查案例。[分压器说明](divider-evidence.mp4)展示原生导出图和报告。工程尺寸、电气性能和制造放行仍需设计者核验。项目公开提交记录从首次公开快照起可查。

赛事要求以[官方活动页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)为准。

#嘉立创EDA AI生态热身赛
