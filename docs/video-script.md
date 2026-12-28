# 比赛演示视频

[完整演示](competition-demo.mp4)约 105 秒，使用中文字幕，无旁白。编辑器部分来自[真实录屏](native-evidence/editor-recording.mp4)，其余说明卡依据仓库内的报告制作。录屏中的料号以 [API 回读](native-evidence/screen-recording-report.json)为准。

| 时间 | 内容 | 证据 |
|---|---|---|
| 0–8 秒 | 场景、工具和交付范围 | Skill 与 README |
| 8–19 秒 | R1 换料目标、原理图与规格核对 | EDA 原生导出图 |
| 19–59 秒 | 隔离副本中的编辑器画面，CLI 驱动同步与保存 | 编辑器实录及操作回执 |
| 59–71 秒 | 保存后独立重开，核对料号、DRC 和飞线 | 编辑器实录报告 |
| 71–81 秒 | 制造文件核对及验证边界 | [原生报告](native-report.json) |
| 81–96 秒 | 同版通过、旧 BOM 与错误封装被拒绝 | [合成数据报告](demo-report.json) |
| 96–105 秒 | 复现入口和支持范围 | 原生演示与离线演示 |

## 重新生成

需要 Python、Pillow、FFmpeg 和支持中文的字体。输出文件须尚不存在。

~~~powershell
python -m pip install Pillow
python -B tools/build_demo_video.py --output competition-new.mp4
~~~

非 Windows 环境可用 `--font` 和 `--bold-font` 指定字体文件。脚本使用仓库中的录屏及报告，生成说明卡并拼接视频。更新证据时需同时核对录屏截取时间和说明文字。

## 发布说明

标题可用「Codex 驱动嘉立创 EDA 完成指定电阻换料与核验」。简介可写「在独立工程中完成 R1 换料、同步、保存重开与制造文件检查，并演示旧 BOM 和封装不一致的拒绝结果。支持范围为单个同封装电阻。#嘉立创EDA AI生态热身赛」

附上公开仓库链接和[赛事活动页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)。发布与报名须由参赛者在对应平台完成。
