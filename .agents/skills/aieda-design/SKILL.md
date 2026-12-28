---
name: aieda-design
description: 用嘉立创 EDA 专业版从直流规格生成双电阻分压器，或在工程副本中受控替换指定电阻，核验原理图、PCB、网络及制造导出。用户要求分压器设计、指定料号改版或检查旧 BOM 时使用。
---

# AIEDA 设计助手

## 从规格生成分压器

1. 读取 references/divider-spec.example.json 和 references/divider-catalog.example.json。确认输入电压范围、目标输出、固定负载、误差上限和功率降额。负载开路时将 load_ohm 设为 null。
2. 只使用设计者批准且规格完整的 0603 电阻目录。先执行 scripts/divider/plan.py，检查最坏情况误差、功耗与耐压。无可行组合时报告约束并停止生成。
3. 用 scripts/divider/design.py 指定 CLI、规格、目录和不存在的输出目录。脚本逐项核对 EDA 库规格，在新工程中摆件、连线、同步 PCB、布线并重开核验。
4. 需要板载接口时添加 `--header`，使用固定的 C56435377 三针通孔排针。J1.1 为 VIN，J1.2 为 MID，J1.3 为 GND。此选项不支持任意连接器替换。
   带接口模式在布线前和保存后检查内嵌 Component Shape 层、板边、间距及通孔焊盘，并对照 references/j1-mechanical.json 的尺寸图。库外形检查仅支持顶层零旋转矩形。推荐孔差异会记录在 mechanical_review，装配与成品孔公差仍须人工复核。
   指定 `--recommended-hole` 时，仅在生成的工程内将 J1 三个圆孔修订为图示 1.02 mm，重开后核验孔径。配合 `--manufacturing` 可核对导出钻孔直径。此选项需要 `--header`。
5. 需要制造文件时为 design.py 添加 `--manufacturing`。脚本重开核验后导出 Gerber、BOM 和贴装表，并核对位号、料号、封装及 Gerber。带排针时同时检查镀铜钻孔记录。
6. 检查 summary.json 中的料号、网表、DRC、飞线和制造文件核对结果。失败时查看 receipts；超时且执行状态未知时先核实会话，禁止自动重发。详见[分压器说明](https://github.com/Chuanxing-Zheng/AIEDA-Design/blob/main/docs/divider-design.md)。

## 现有工程换料

1. 读取 references/workflow.md，确认目标工程、图页、PCB、位号和批准的电气约束。先查询本机 CLI 版本与 API。用 scripts/inspect_project.py 在副本中获取图页和 PCB 标识。
2. 在独立目录复制完整工程。只操作本次创建的 CLI 无头会话。确认路径、旧料号、目标库器件及封装。
3. 复制 references/config.template.json，填入经过确认的配置，再使用 scripts/revise.py。原生 Source replace 会检查符号容差。失败时保留副本和回执，检查原因后另建运行目录。
4. 核对保存、重开、网络、位置、DRC 和飞线，检查导出 BOM 与坐标表。执行 scripts/check_bom.py 检测混版。
5. 报告实际通过、失败、未知和未执行项。关闭本次会话。禁止修改原件、下单或发布。
