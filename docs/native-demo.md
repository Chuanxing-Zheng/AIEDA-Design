# 原生分压器演示

演示在新建的本地目录工程中生成两个 0603 电阻，建立 VIN、MID、GND 网络，关联 PCB，摆件、绘制板框并连接 MID。随后调用 Skill 的真实换料脚本，仅将 R1 从 C23186 换为 C144111。R2 保持原料号。

![分压器连接与换料示意](native-divider.svg)

上图为原创连接示意，实际工程以 EDA 文件和网表为准。VIN 和 GND 在此演示中各只有一个焊盘，没有外部连接器。该板用于验证自动化链路，尚未完成实物和制造工艺验收。

## 复现

需要 Windows、已连接且版本匹配的嘉立创 EDA 专业版 CLI、可访问对应系统器件库，以及 Python 3.10+ 和仓库依赖。已在 4.1.128 上完成一次从零构建和换料验证。其他版本的 API 兼容性需自行核查。

```powershell
python -m pip install -r requirements.txt
$cli = 'C:/path/to/lceda-pro.exe'
& $cli doctor
python -B examples/native_divider/run.py --cli $cli --out native-demo-run
```

输出目录必须不存在。脚本逐步创建独立工程并在每一步关闭自己的会话，随后在副本执行 Skill。运行可能需要数分钟。超时后先核查会话状态和本地回执，避免重发写入。

`DividerDemo/` 保存换料前工程，`revision/project/` 保存换料后工程，`revision/receipts/` 保存原始回执，`summary.json` 保存无路径摘要。制造文件位于 `revision/project/manufacturing/aieda-revision/`。原始回执可能包含本机路径和账户信息，请留在本地。

## 验收范围

实际复现核对原理图与 PCB 逐引脚网络，换料前后器件位置、旋转、封装名称和网络，保存重开后的原生 DRC 与飞线，以及 BOM 和贴装表。结果见 [脱敏报告](native-report.json)。

此示例未验证逐线几何、全部焊盘细节、器件实际电气性能、装配净距及工厂 DFM。库器件及生成的工程适用各自的许可。使用者需自行访问有权使用的器件库。

另一次隔离换料与保存重开结果见 [原生验证证据](native-evidence/README.md)。其中提供 EDA 导出的原理图、脱敏回执及标明来源的证据回放。
