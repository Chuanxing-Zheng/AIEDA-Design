# 本次原生验证证据

本次在 EDA 专业版 4.1.128 的独立工程副本中执行 R1 换料。R2 保持 C23186。保存后从磁盘复制工程，重新打开并读取原理图和 PCB，DRC 与飞线均为 0。

- [report.json](report.json) 包含换料回执和独立副本重开结果，已去除本机路径。
- [schematic.png](schematic.png) 来自 EDA 原生 PNG 导出。
- [replay.mp4](replay.mp4) 使用原生导出图和真实回执制作。PCB 部分根据 API 返回的引脚及走线坐标绘制，仅为坐标与网络示意。视频没有编辑器屏幕录像或旁白。

本次几何核对涵盖器件位置、旋转和封装名称。逐线几何、焊盘细节、实物性能与工厂 DFM 仍需单独验证。复现步骤见 [原生分压器演示](../native-demo.md)。

## 编辑器实录

[editor-recording.mp4](editor-recording.mp4) 录制了另一次隔离副本运行中的真实 EDA 编辑器画面。Codex 经 CLI 调用 EDA API 执行换料、同步和保存。视频经过裁切并加入说明卡，无旁白。画面未展示料号属性面板，料号以 API 回读为准。

[screen-recording-report.json](screen-recording-report.json) 保存该次操作回执及磁盘副本重开检查。
