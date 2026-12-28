"""根据原生导出图和验收摘要生成分压器说明视频。需要 Pillow 和 FFmpeg。"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
    parser.add_argument("--bold-font", default="C:/Windows/Fonts/msyhbd.ttc")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("输出文件已存在")
    report = json.loads((ROOT / "docs/divider-hole-report.json").read_text(encoding="utf8"))
    assert report["netlist_verified"] and report["manufacturing"]["pass"]
    assert report["drc"] == report["rats"] == 0
    assert report["manufacturing"]["plated_drill_sizes_mm"] == [report["after_hole_mm"]]
    regular = lambda n: ImageFont.truetype(args.font, n)
    bold = lambda n: ImageFont.truetype(args.bold_font, n)
    evidence = ROOT / "docs/native-evidence"

    def slide(section, title, rows, picture=None):
        im = Image.new("RGB", (1280, 720), "#0c1827")
        d = ImageDraw.Draw(im)
        d.rectangle((48, 48, 54, 650), fill="#40d6ba")
        d.text((84, 40), "AIEDA  /  " + section, font=regular(22), fill="#40d6ba")
        d.text((82, 86), title, font=bold(42), fill="#e9f1fa")
        y = 164
        if picture:
            src = Image.open(evidence / picture).convert("RGB")
            src.thumbnail((1080, 330), Image.Resampling.LANCZOS)
            d.rounded_rectangle((82, y, 1198, y+344), radius=12, fill="white")
            im.paste(src, ((1280-src.width)//2, y+(344-src.height)//2))
            y += 360
        for row in rows:
            d.rounded_rectangle((82, y, 1198, y+57), radius=8, fill="#172b40")
            d.text((102, y+10), row, font=regular(24), fill="#e9f1fa")
            y += 66
        d.text((84, 670), "#嘉立创EDA AI生态热身赛  /  原生导出与报告说明", font=regular(18), fill="#a8bed1")
        return im

    slides = [
        (8, slide("设计任务", "按规格生成带接口分压器", [
            "输入  ·  4.95–5.05 V，目标 3.2 V，负载 100 kΩ",
            "选料  ·  R1 = 5.1 kΩ，R2 = 10 kΩ",
            "流程  ·  Codex Skill 调用嘉立创 EDA 专业版 CLI"])),
        (12, slide("原理图 / EDA 原生 PNG", "核对接口与网络", [
            "J1.1 = VIN，J1.2 = MID，J1.3 = GND",
            "标称输出 3.2031 V，容差范围见设计报告"], "divider-header-schematic.png")),
        (12, slide("PCB / EDA 原生 PDF 顶面", "检查摆件与连通", [
            "重开核对  ·  网表通过，DRC = 0，飞线 = 0",
            "库外形间距检查通过，机械装配仍需复核"], "divider-header-pcb-top.png")),
        (12, slide("工程封装修订", "核对 J1 推荐孔径", [
            f"料号 {report['part']}  ·  工程孔径 {report['before_hole_mm']:.2f} → {report['after_hole_mm']:.2f} mm",
            f"焊盘 1.80 mm  ·  名义最小环宽 {report['nominal_min_annulus_mm']:.2f} mm",
            "仅修改工程副本  ·  原生保存后再次读取孔径"])),
        (10, slide("制造导出 / 实际文件检查", "核对钻孔与制造文件", [
            "Gerber 镀通孔钻孔文件  ·  3 个 1.02 mm 孔",
            "BOM 与贴装表位号、料号和封装核对通过",
            "成品孔公差、插接方向和装配空间需实物确认"])),
        (10, slide("复现入口", "从仓库运行完整流程", [
            "design.py  ·  --header --recommended-hole --manufacturing",
            "详见 docs/divider-design.md 与 docs/divider-hole-report.json",
            "本视频使用原生导出图和验收摘要制作，尚未进行实物装配"])),
    ]

    def run(parts):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", *map(str, parts)], check=True)

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        clips = []
        for i, (seconds, im) in enumerate(slides):
            png, clip = temp / f"{i}.png", temp / f"{i}.mp4"
            im.save(png)
            run(["-loop", "1", "-framerate", "24", "-i", png, "-t", seconds,
                 "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                 "-threads", "4", "-pix_fmt", "yuv420p", "-r", "24", clip])
            clips.append(clip)
        listing = temp / "concat.txt"
        listing.write_text("".join("file '" + p.as_posix() + "'\n" for p in clips), encoding="utf8")
        run(["-f", "concat", "-safe", "0", "-i", listing, "-c", "copy",
             "-movflags", "+faststart", args.output.resolve()])


if __name__ == "__main__":
    main()
