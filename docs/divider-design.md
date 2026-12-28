# 参数化直流分压器

## 带三针接口的版本

在下面的设计命令末尾添加 `--header`，即可加入固定型号 C56435377 的 2.54 mm 三针通孔排针。J1.1 接 VIN，J1.2 接 MID，J1.3 接 GND。使用新输出目录，例如

```powershell
python -B "$s/scripts/divider/design.py" --cli $cli --spec $spec --catalog $catalog --out divider-header-run --header --manufacturing
```

此模式核对 J1 的库属性、原理图和 PCB 的逐引脚网络，并检查制造文件中的镀铜钻孔。排针是通孔器件，贴装表中的记录用于核对，装配工艺须自行确认。负载仍接在 MID 与 GND 之间，按规格作为板外计算条件。

示例在 EDA 4.1.128 上验证通过，J1、R1、R2 均出现在 BOM 和贴装表中。Gerber 含 3 个 1 mm 镀铜孔。详见[脱敏报告](divider-header-report.json)。

### 库外形检查

带接口模式在布线前和最终保存后读取工程内嵌封装的 Component Shape 层，检查矩形外形之间及其到板边的距离。J1 库外形为 8.02 × 2.50 mm，距 R1、R2 各 2.668 mm，距板边 1.290 mm。J1 焊盘间距为 2.54 mm，1 号焊盘为方形。结果写入 `receipts/placement-shape-check.json` 和 `receipts/final-shape-check.json`。

检查器仅支持本生成器的顶层、零旋转、矩形外形与矩形板框。缺少外形或遇到不支持的几何时会停止。库外形不能代替厂家本体尺寸或 courtyard。

### J1 尺寸图复核

已通过 Edge 打开 [LCSC 所附尺寸图](https://item.szlcsc.com/datasheet/YXY-PM2.54-1X3PIN-DIP-H8.5Y/60859821.html)，图纸版本 A。三位本体标称长 8.12 mm、宽 2.50 mm，图示公差分别为 ±0.30 mm、±0.15 mm。图示引脚截面为 0.64 × 0.40 mm，推荐 PCB 孔径为 1.02 mm。图纸记录见 Skill 的 `references/j1-mechanical.json`。

库外形 8.02 × 2.50 mm 落在上述本体尺寸范围内。三个库孔均为 1.00 mm，焊盘为 1.80 × 1.80 mm，标称最小环宽为 0.40 mm。库孔比图示推荐值小 0.02 mm，检查报告将其列为待复核项。几何检查通过仅表示所检查的库几何满足脚本条件。成品孔公差、镀层、配合件方向和插拔空间仍需确认。若决定改孔，应在工程副本中更新封装并重新执行 DRC、连通和制造导出检查。

本次原生运行的布线前和保存后检查均通过，DRC 和飞线均为 0。制造导出核对通过，机械放行仍待确认。见[机械复核报告](divider-mechanical-report.json)。

如需在新生成的工程中采用图示推荐孔径，在命令中同时指定 `--header --recommended-hole --manufacturing`。

```powershell
python -B "$s/scripts/divider/design.py" --cli $cli --spec $spec --catalog $catalog --out divider-hole-run --header --recommended-hole --manufacturing
```

此选项在布线后关闭本次会话，核对 J1 料号及独占封装，将工程副本内嵌的三个圆孔改为 1.02 mm，并在 receipts 中保留修改前的 PCB。随后用 EDA 重开检查网表、DRC、飞线和保存后的孔径。制造检查还会核对镀铜钻孔文件中的实际刀具直径与三个孔位记录。原库器件保持不变，重新同步库封装可能恢复原孔径，须重新检查。成品孔公差、配合方向和装配空间仍待确认。

```powershell
python -B "$s/scripts/divider/check_layout_geometry.py" --pcb divider-header-run/DividerDemo/pcb/DividerPCB.epcb2
```

此入口从规格选择两只 0603 电阻，并用嘉立创 EDA 专业版生成原理图和 PCB。已用 EDA 4.1.128 实测。支持固定电阻负载或开路，拓扑固定为 VIN → R1 → MID → R2 → GND，负载接在 MID 与 GND 之间。负载是计算条件，工程不包含外接负载器件。添加 `--header` 可增加三针接口。

## 准备输入

复制 Skill 的 `references/divider-spec.example.json` 和 `references/divider-catalog.example.json`。规格中的 `vin_min`、`vin_max`、`target_v` 单位为 V，`load_ohm` 单位为 Ω，开路填写 `null`。`max_error_pct` 是相对目标电压的最大允许百分比，`power_fraction` 是额定功率允许使用的比例，例如 0.5 表示 50%。

目录只能填写设计者批准的 0603 电阻，料号须唯一。每项必须提供 `Value`、`Tolerance`、`Power(Watts)`、`Voltage-Supply(Max)` 和 `Supplier Footprint`，格式参照示例。原生执行会按字符串核对 EDA 库中的这些属性。库信息缺失或变化时会停止，需重新确认规格。

## 运行

在仓库根目录执行，输出目录须尚不存在。先安装 Python 3.10+，连接已启动的嘉立创 EDA 专业版，并用 CLI 的 `doctor` 检查连接。

```powershell
$s = '.agents/skills/aieda-design'
$cli = 'C:/path/to/lceda-pro.exe'
$spec = "$s/references/divider-spec.example.json"
$catalog = "$s/references/divider-catalog.example.json"
python -B "$s/scripts/divider/plan.py" --spec $spec --catalog $catalog
python -B "$s/scripts/divider/design.py" --cli $cli --spec $spec --catalog $catalog --out divider-run
```

第一条命令仅计算，不调用 EDA。第二条命令创建独立工程，核对器件并完成布局布线。成功时打开 `divider-run/DividerDemo/DividerDemo.eprj3`，查看 `plan.json`、`summary.json` 和 `receipts/`。无可行组合时不会创建工程。若 CLI 超时且状态未知，先查 `receipts/session-uncertain.json` 和 EDA 会话，核实后再决定是否重跑。

需要制造文件时，在设计命令末尾添加 `--manufacturing`，并使用新的输出目录。需先执行 `python -m pip install -r requirements.txt`。导出位于 `DividerDemo/manufacturing/aieda-divider/`，包含 Gerber、BOM 和毫米单位贴装表。脚本重开核对网表、料号、DRC 和飞线，再检查两张表的位号、料号、封装及 Gerber 压缩包的铜层和板框。结果保存在 `summary.json` 与 `receipts/export-check.json`。

```powershell
python -m pip install -r requirements.txt
python -B "$s/scripts/divider/design.py" --cli $cli --spec $spec --catalog $catalog --out divider-manufacturing-run --manufacturing
```

## 计算与验收

令下臂与负载的并联值为 `Rb`，开路时 `Rb = R2`。输出为 `Vout = Vin × Rb / (R1 + Rb)`。最小输出取最低输入、R1 上限和 R2 下限，最大输出取最高输入、R1 下限和 R2 上限。脚本按独立容差计算，并以保守功耗与电压上界检查降额和耐压。合格组合按最坏误差、功耗和料号排序。

示例输入为 4.95–5.05 V，目标 3.2 V，负载 100 kΩ。选中 R1 为 C23186（5.1 kΩ），R2 为 C25804（10 kΩ）。标称输出 3.2031 V，最坏范围 3.1492–3.2572 V，最大相对误差 1.7889%。原理图与 PCB 重开后料号一致，网表核验通过，DRC 和飞线均为 0。详见[脱敏报告](divider-design-report.json)。

已在 EDA 4.1.128 上验证制造导出，BOM 和贴装表均包含预期位号及料号，Gerber 压缩包检查通过。默认版本板上仅有两只电阻，外部连接方式需按实际应用设计。导出文件须经人工核对后才能用于制造。

计算假设理想电压源、固定电阻负载和直流稳态。温漂、源阻抗、负载变化、瞬态、器件额定值随温度变化和实物性能需另行验证。零 DRC 不代表量产放行。

带连接器的工程可使用 `--header --recommended-hole --manufacturing`，将 J1 的工程封装孔径修订为图纸推荐的 1.02 mm。原生重开和镀通孔钻孔文件均已核对，见[孔径验收报告](divider-hole-report.json)。成品孔公差、插接方向和装配空间仍需实物确认。重新同步库封装可能覆盖工程内修改。

原生导出图见[原理图](native-evidence/divider-header-schematic.png)和[PCB 顶面](native-evidence/divider-header-pcb-top.png)。[64 秒说明视频](divider-evidence.mp4)使用这些图和验收报告制作。重新生成视频需 Pillow、FFmpeg 和中文字体。

```powershell
python -m pip install Pillow
python -B tools/build_divider_evidence_video.py --output divider-evidence-new.mp4
```
