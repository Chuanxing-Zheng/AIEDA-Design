"""根据仓库内真实录屏和验证报告生成比赛演示，需 Pillow 和 FFmpeg。"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/native-evidence'
SIZE = (1280, 720)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--font', default='C:/Windows/Fonts/msyh.ttc')
    parser.add_argument('--bold-font', default='C:/Windows/Fonts/msyhbd.ttc')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('输出文件已存在，请选择新路径')
    def font(n, bold=False):
        return ImageFont.truetype(args.bold_font if bold else args.font, n)
    report = json.loads((EVIDENCE/'screen-recording-report.json').read_text(encoding='utf8'))
    op, reopened = report['operation'], report['reopen']
    assert op['saved'] and op['pcbSaved'] and reopened['reopened']
    demo = json.loads((ROOT/'docs/demo-report.json').read_text(encoding='utf8'))
    assert demo['passed'] and all(c['matches_expectation'] for c in demo['cases'].values())
    native = json.loads((ROOT/'docs/native-report.json').read_text(encoding='utf8'))
    assert native['bom_placement_check']
    bg, fg, muted, accent = '#0c1827', '#e9f1fa', '#a8bed1', '#40d6ba'

    def slide(path, section, title, rows, schematic=False):
        im = Image.new('RGB', SIZE, bg)
        d = ImageDraw.Draw(im)
        d.rectangle((56, 54, 62, 658), fill=accent)
        d.text((92, 48), 'AIEDA  /  '+section, font=font(23), fill=accent)
        d.text((90, 100), title, font=font(44, True), fill=fg)
        y = 204
        if schematic:
            src = Image.open(EVIDENCE/'schematic.png').convert('RGB')
            src.thumbnail((1080, 150))
            d.rounded_rectangle((90, y, 1190, y+170), radius=12, fill='white')
            im.paste(src, (640-src.width//2, y+(170-src.height)//2))
            y += 196
        for row in rows:
            d.rounded_rectangle((90, y, 1190, y+66), radius=10, fill='#172b40')
            d.text((112, y+13), row, font=font(25), fill=fg)
            y += 78
        d.text((92, 664), '#嘉立创EDA AI生态热身赛', font=font(19), fill=muted)
        im.save(path)

    def run(cmd):
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *map(str, cmd)], check=True)

    encode = ['-an','-c:v','libx264','-preset','fast','-crf','19','-threads','4',
              '-pix_fmt','yuv420p','-r','24','-movflags','+faststart']
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        slide(t/'intro.png', '项目介绍', '指定电阻换料与核验', [
            '场景  ·  工程改版时，只替换指定的一颗电阻',
            '方法  ·  Codex Skill 经 CLI 驱动嘉立创 EDA 专业版',
            '交付  ·  独立工程副本、操作回执与制造文件'])
        slide(t/'input.png', '输入与范围  /  原生导出图', '只修改 R1', [
            f"目标  ·  {op['old']} → {op['newPart']}，R2 保持 C23186",
            '先核对 0603 封装、阻值、容差、功率与耐压'], schematic=True)
        slide(t/'result.png', '操作回执  /  独立重开', '保存后核对结果', [
            '原理图与 PCB  ·  R1 = C144111，R2 = C23186',
            f"重开检查  ·  DRC = {reopened['drc']}，飞线 = {reopened['rats']}",
            '操作回执  ·  同步与保存成功，网络和器件几何核对一致'])
        slide(t/'manufacturing.png', '制造文件  /  原生验证报告', '核对同一次导出', [
            'Gerber、BOM、PickPlace 由原生验证流程导出',
            'BOM 与贴装表检查通过  ·  详见 native-report.json',
            '逐线几何、焊盘细节与实物性能仍需单独验证'])
        slide(t/'offline.png', '异常处理  /  合成数据测试', '三种检查结果', [
            f"同版文件  ·  退出码 {demo['cases']['same_revision']['actual_exit']}，通过",
            f"旧 BOM  ·  退出码 {demo['cases']['stale_bom']['actual_exit']}，拒绝",
            f"封装不一致  ·  退出码 {demo['cases']['wrong_footprint']['actual_exit']}，拒绝"])
        slide(t/'close.png', '复现与边界', '从仓库开始复现', [
            '原生流程  ·  python -B examples/native_divider/run.py --help',
            '离线案例  ·  python -B examples/offline_demo.py --help',
            '范围  ·  单个同封装电阻；需要有效的 EDA 环境与器件库'])
        clips = []
        def still(name, seconds):
            out = t/(name+'.mp4')
            run(['-loop','1','-framerate','24','-i',t/(name+'.png'),'-t',str(seconds),*encode,out])
            clips.append(out)
        still('intro', 8)
        still('input', 11)
        out = t/'recording.mp4'
        run(['-ss','4','-i',EVIDENCE/'editor-recording.mp4','-t','39.666667',*encode,out])
        clips.append(out)
        still('result', 12)
        still('manufacturing', 10)
        still('offline', 15)
        still('close', 9)
        listing = t/'concat.txt'
        listing.write_text(''.join("file '"+p.as_posix()+"'\n" for p in clips), encoding='utf8')
        run(['-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',args.output.resolve()])


if __name__ == '__main__':
    main()
