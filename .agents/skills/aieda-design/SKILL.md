---
name: aieda-design
description: 在嘉立创 EDA 专业版工程副本中受控替换指定电阻，核验原理图、PCB、网络及制造导出。用户要求指定料号改版、拒绝不兼容换料或检查旧 BOM 时使用。
---

# AIEDA 改版助手

1. 读取 references/workflow.md，确认目标工程、图页、PCB、位号和批准的电气约束。先查询本机 CLI 版本与 API。用 scripts/inspect_project.py 在副本中获取图页和 PCB 标识。
2. 在独立目录复制完整工程。只操作本次创建的 CLI 无头会话。确认路径、旧料号、目标库器件及封装。
3. 复制 references/config.template.json，填入经过确认的配置，再使用 scripts/revise.py。原生 Source replace 会检查符号容差。失败时保留副本和回执，检查原因后另建运行目录。
4. 核对保存、重开、网络、位置、DRC 和飞线，检查导出 BOM 与坐标表。执行 scripts/check_bom.py 检测混版。
5. 报告实际通过、失败、未知和未执行项。关闭本次会话。禁止修改原件、下单或发布。
