# AIEDA 改版助手

Codex Agent Skill 调用嘉立创 EDA 专业版 CLI，按直流规格生成双电阻分压器，或在完整工程的独立副本中替换指定电阻，核对原理图、PCB 和制造文件。

分压器设计从输入电压、目标电压、负载与降额约束中选择已批准的 0603 电阻，生成并核验原生工程。现有工程换料支持单个位号的同封装电阻，输出独立工程、操作回执、Gerber、BOM 和贴装表。

**参数化设计**　[运行说明与计算方法](docs/divider-design.md) · [实测摘要](docs/divider-design-report.json)。新建分压器的示例已在 EDA 4.1.128 上通过网表、DRC、飞线和制造文件一致性检查。添加 `--manufacturing` 可导出 Gerber、BOM 和贴装表。

添加 `--header` 可生成带 2.54 mm 三针通孔接口的版本，J1 依次连接 VIN、MID、GND。[带接口验证报告](docs/divider-header-report.json)记录网表和镀铜钻孔检查结果。[库外形复验](docs/divider-shape-report.json)记录布线前后间距，厂家尺寸图仍需核对。

添加 `--header --recommended-hole --manufacturing` 可将 J1 工程孔径修订为 1.02 mm，并核对实际钻孔导出。[孔径验收](docs/divider-hole-report.json) · [64 秒原生图与报告说明](docs/divider-evidence.mp4)。成品孔公差与装配空间仍需实物确认。

**原生演示**　[从零构建分压器并验证换料](docs/native-demo.md)已在 EDA 4.1.128 上复跑通过，包含原理图、PCB、重开检查和制造文件核对。

[查看本次原生验证证据](docs/native-evidence/README.md)、[编辑器实录](docs/native-evidence/editor-recording.mp4)和[比赛完整演示](docs/competition-demo.mp4)。

## 环境

- Windows，嘉立创 EDA 专业版桌面客户端和 CLI。实际验证版本为 4.1.128，其他版本须核对本机 API。
- Python 3.10+，依赖 `openpyxl`。
- 有权使用的完整 `.eprj3` 目录工程，包含原理图和 PCB 文件。

```powershell
python -m pip install -r requirements.txt
$cli = 'C:/path/to/lceda-pro.exe'
& $cli --help | Out-String
& $cli doctor | Out-String
```

CLI 需连接桌面编辑器且版本匹配。CLI 的 `doc api` 可查询当前版本的接口签名。脚本不会安装或启动云端服务。

## 安装 Skill

建议先克隆完整仓库，按上文安装 `requirements.txt`，在仓库根目录打开 Codex。若在其他项目使用，将 `.agents/skills/aieda-design` 整目录复制到目标项目的 `.agents/skills/` 下，并执行 `python -m pip install "openpyxl>=3.1,<4"`。重新打开项目后检查 Skill 是否出现。独立复制时，仓库的演示、测试和文档仍可在原仓库查阅。可以向 Codex 提出如下请求。

> 在这个嘉立创 EDA 工程的独立副本中，将指定电阻换为我确认的料号。先核对位号、封装和电气规格，再保存重开并核验制造导出。原工程保持不变。

也可以提出分压器设计请求，例如输入 4.95–5.05 V、目标 3.2 V、负载 100 kΩ、误差不超过 3%，并提供批准的电阻目录。执行步骤见 [参数化分压器](docs/divider-design.md)。

提供工程路径、位号、旧新料号及设计者确认的规格。缺少信息时先检查工程并补齐配置。执行流程见 [Skill](.agents/skills/aieda-design/SKILL.md)。

## 运行

在仓库根目录执行。以下路径为示例，替换为本机路径。输出目录须不存在且位于源工程之外。

```powershell
$s = '.agents/skills/aieda-design'
$src = 'C:/path/to/board/board.eprj3'
python -B "$s/scripts/inspect_project.py" --cli $cli --project $src --ref R3 --out inspect-run
Copy-Item "$s/references/config.template.json" config.local.json
```

从 `inspect-run/inspection.json` 获取图页、PCB 标识与原器件规格。核对目标器件的电气参数和焊盘映射，填好 `config.local.json` 中所有占位符，再执行。

```powershell
python -B "$s/scripts/revise.py" --cli $cli --project $src --config config.local.json --out revision-run
```

成功时退出码为 0。新制造文件位于 `revision-run/project/manufacturing/aieda-revision/`，回执位于 `revision-run/receipts/`。工程内其他制造目录可能是历史导出，勿混用。

```powershell
python -B "$s/scripts/check_bom.py" --bom revision-run/project/manufacturing/aieda-revision/revision-BOM.xlsx --placement revision-run/project/manufacturing/aieda-revision/revision-PickPlace.xlsx --ref R3 --part C123456
```

最后一条命令的位号和料号须替换为实际值。脚本超时后先核实会话与副本状态，避免自动重发。详见 [工作流程与边界](.agents/skills/aieda-design/references/workflow.md)。

## 测试

### 无需 EDA 的演示

安装依赖后，在仓库根目录执行以下命令。输出目录须尚不存在。

```powershell
python -m pip install -r requirements.txt
python -B examples/offline_demo.py --out demo-run
```

演示生成原创合成 BOM 和贴装表，并调用项目的实际核对脚本。`demo-run/report.json` 记录同版通过、旧 BOM 拒绝和封装不一致拒绝三项结果。预期拒绝也会被记为演示成功。此演示不启动 EDA，不能证明原生换料成功。详见 [演示说明](docs/demo.md)。

### 自动化测试

离线测试使用原创合成表格，不需要 EDA。

```powershell
python -B -m unittest discover -s tests -v
```

真实 EDA 集成测试需要自备有权使用的工程、旧 BOM 和两份配置。A 为兼容换料，B 为同一工程中预期封装不匹配的换料，C 混用旧 BOM 后复检。

```powershell
python -B tests/run_cases.py --cli $cli --project $src --config config.local.json --reject-config reject.local.json --old-bom C:/path/to/old/BOM.xlsx --out cases-run
python -B tests/compare.py --cli $cli --project $src --config config.local.json --out compare-run
```

两份配置使用相同源工程。B 应指定与目标封装不同的库料号，并填写与原器件一致的批准规格以到达封装检查。对照脚本会各执行一次 Skill 和 CLI 编排，复用相同原生核验代码。

测试范围与本地实测见 [验收记录](docs/validation.md)。仓库不包含第三方工程或私有回执，真实集成测试需自行提供授权工程。首次发布步骤见 [发布前检查](docs/publish.md)。

### 三个比赛验收案例

安装依赖后，在仓库根目录逐条运行。三个命令均应返回 0，表示断言符合预期。

```powershell
python -B tests/test_offline.py BomTests.test_same_revision_and_exact_supplier_suffix
python -B tests/test_offline.py BomTests.test_stale_bom_is_rejected
python -B tests/test_offline.py BomTests.test_wrong_footprint_is_rejected
```

案例依次验证同版制造文件通过、旧 BOM 被拒绝、封装不一致被拒绝。拒绝案例的检查程序返回 1，测试捕获并核对该结果。三个案例使用合成表格，原生设计与换料另见 [比赛验收表](docs/competition.md)。

## 限制与安全

脚本核对器件位置、旋转、封装名称与逐引脚网络，调用原生 DRC 和飞线检查。逐线几何、焊盘细节、电路仿真及实物性能须另行验证。规格字段按字符串严格匹配，缺项或不一致会拒绝操作。设计者负责确认实际电路与制造适用性。

不会下单、发布工程或修改源工程。请勿公开含个人路径、账号信息或未经授权工程的运行回执。报告问题时先脱敏，参见 [安全说明](SECURITY.md)。

## 许可

本仓库代码采用 [MIT](LICENSE)。嘉立创 EDA、器件库与用户提供工程各自适用其许可。

## 嘉立创 EDA AI 生态热身赛

#嘉立创EDA AI生态热身赛

完整演示约 105 秒，包含真实编辑器画面、操作回执和合成数据拒绝案例。视频使用中文字幕，无旁白。生成方法见 [演示视频说明](docs/video-script.md)。

目标、验收方法和三个独立运行案例见 [比赛目标验收表](docs/competition.md)。录制时可使用 [演示脚本](docs/video-script.md)。

报名介绍与模型验证范围见 [比赛项目说明](docs/submission.md)。
