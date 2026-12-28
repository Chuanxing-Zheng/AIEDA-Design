# 比赛演示提纲

## 目标验收表

| 目标 | 运行或检查方法 | 通过条件 | 证据 |
|---|---|---|---|
| 按规格生成分压器 | 执行[参数化设计](divider-design.md) | 电气约束通过，原理图与 PCB 料号和网表一致，DRC 与飞线为 0 | [设计摘要](divider-design-report.json) |
| 导出分压器制造文件 | 为设计命令添加 `--manufacturing` | BOM 与贴装表位号、料号及封装一致，Gerber 铜层和板框存在 | [设计摘要](divider-design-report.json) |
| 生成带接口分压器 | 添加 `--header --manufacturing` | J1 引脚网络正确，DRC 和飞线为 0，镀铜钻孔存在 | [接口摘要](divider-header-report.json) |
| 核对库外形 | 带接口模式在布线前和保存后检查 Component Shape 层 | 支持的矩形外形不相交且位于板内，未知机械尺寸单独标记 | [外形复验](divider-shape-report.json) |
| 修订接口孔径 | 添加 `--header --recommended-hole --manufacturing` | 原生重开保留 1.02 mm，镀通孔钻孔文件有 3 个对应孔 | [孔径验收](divider-hole-report.json) |
| 指定电阻同封装换料 | 按 [原生演示](native-demo.md) 运行 | R1 换料，R2 保持，保存重开后网络一致 | [原生摘要](native-report.json) |
| 制造文件一致 | 核对同版 BOM 与贴装表 | 检查通过，退出码 0 | [离线报告](demo-report.json) |
| 拒绝旧 BOM | 混用旧 BOM 与新贴装表 | 检出差异，退出码 1 | [离线报告](demo-report.json) |
| 拒绝封装不一致 | 使用错误封装的贴装表 | 检出差异，退出码 1 | [离线报告](demo-report.json) |
| 保留源工程 | 使用独立输出目录执行换料 | 原工程不改动，输出含核验回执 | [工作流程](../.agents/skills/aieda-design/references/workflow.md) |

## 三个可运行案例

先在仓库根目录执行 `python -m pip install -r requirements.txt`。以下案例使用合成数据，无需 EDA。每条命令均应返回 0，表示断言符合预期。

```powershell
python -B tests/test_offline.py BomTests.test_same_revision_and_exact_supplier_suffix
python -B tests/test_offline.py BomTests.test_stale_bom_is_rejected
python -B tests/test_offline.py BomTests.test_wrong_footprint_is_rejected
```

也可执行 `python -B examples/offline_demo.py --out demo-run` 查看实际生成的表格和报告。输出目录必须尚不存在。离线案例验证制造文件检查，原生换料需按上表单独复现。

## 开发记录与提交边界

公开仓库从首次公开快照开始保留真实提交记录。此前的本地开发和验证见 [验收记录](validation.md)。公开提交历史无法证明此前每一步的时间顺序，后续改动应通过真实提交记录保留。

## 展示目标

展示 Codex 如何调用嘉立创 EDA 专业版，按规格生成双电阻分压器，并在独立工程中完成指定电阻换料。两条流程均保留可核验结果。[完整演示](competition-demo.mp4)展示换料流程，参数化设计可按[设计说明](divider-design.md)复现。视频制作方法见[视频说明](video-script.md)。

[分压器补充说明](divider-evidence.mp4)使用 EDA 原生导出图和验收报告，展示接口、孔径修订与钻孔核验。该视频为说明卡，编辑器实录见[完整演示](competition-demo.mp4)。生成方式见[分压器说明](divider-design.md)。

## 建议演示顺序

1. 展示 [Skill](../.agents/skills/aieda-design/SKILL.md) 和输入配置，指出目标位号、原料号、新料号与批准规格。
2. 打开 [原生分压器演示](native-demo.md)，说明 R1 和 R2 的网络关系以及副本保护。
3. 执行复现入口，或展示事先生成的真实回执。说明原理图与 PCB 同步、保存重开和 DRC、飞线检查。
4. 打开 BOM 和贴装表，展示 R1 新料号与 R2 未变。展示 [脱敏摘要](native-report.json)。
5. 展示离线测试中旧 BOM 被拒绝的结果，说明失败时需要人工核查的边界。

## 提交前核查

按照[赛事活动页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)核对报名资格、提交入口、视频要求、授权和必填材料。README 与视频简介保留话题 `#嘉立创EDA AI生态热身赛`。另行参加[全民传播活动](https://oshwhub.com/activities/ai-hardware-tool-ecosystem/share)时，核对公开发布、活动链接和不少于 60 秒等要求。仓库提供复现代码与验证记录。原生器件库和工程文件的公开许可需单独确认。当前演示未覆盖任意电路自动设计、实物性能或量产放行。
