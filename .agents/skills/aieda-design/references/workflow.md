# 使用范围

依赖 Python 3、openpyxl、嘉立创 EDA 专业版 CLI。已验证环境为 4.1.128。CLI 使用 doc api 查询版本对应签名。源工程必须是完整的 .eprj3 目录工程。脚本生成独立副本，运行目录须不存在。

配置字段 schematic_name、page_name、page_uuid、pcb_uuid、ref、old_part、new_part、approved 分别指定工程和目标。approved 含 Value、Tolerance、Power(Watts)、Voltage-Supply(Max)、Supplier Footprint 的批准目标值。另需确认实际电路适用性和封装焊盘映射。脚本仅覆盖单个电阻的同封装替换。

原生 sch_SourcePrimitiveComponent.replace 需要系统库的器件名称。符号外框不兼容会拒绝。只改 supplierId 无法保证器件身份与贴装型号一致。修改后必须同步 PCB 并核对 BOM 与坐标表。

运行 python scripts/revise.py --help 查看入口。配置模板见 references/config.template.json。运行 scripts/inspect_project.py 获取图页和 PCB 标识。运行时自动绑定副本的项目标识。模板中的占位符须全部替换。

CLI invoke 超时不保证编辑已停止。脚本识别结构化超时、未知状态和无法解析的回执，保留会话与副本，并写入 `session-uncertain.json`。先核实实际执行状态，禁止自动重试。保存回执须结合重开验证。几何核对范围为器件位置、旋转、封装标识及网络，未覆盖逐线几何比较。
