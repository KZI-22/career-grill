"""Generate a Chinese A4 resume from JSON. Never overwrite an existing file."""
import argparse
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path
import json

from validate_resume import ASSETS, load, verify

try:
    from docx import Document
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor
except ImportError:
    raise SystemExit('生成简历需要 python-docx。请使用带依赖的 Python。')


def build(data, output, cjk):
    theme = json.loads((ASSETS / 'templates/zh-classic.json').read_text('utf-8'))
    fonts = theme['cjk_font']
    cjk = cjk or fonts.get(platform.system(), fonts['default'])
    doc = Document()
    title_border = doc.styles['Title'].element.find('.//'+qn('w:pBdr'))
    if title_border is not None:
        title_border.getparent().remove(title_border)
    doc.core_properties.author = ''
    doc.core_properties.comments = ''
    page = doc.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.top_margin = page.bottom_margin = Mm(theme['vertical_mm'])
    page.left_margin = page.right_margin = Mm(theme['margin_mm'])
    width = page.page_width - page.left_margin - page.right_margin

    def para(style='Normal', before=0, after=0, height=None, keep=False):
        p = doc.add_paragraph(style=style)
        fmt = p.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing = Pt(height or theme['line_pt'])
        fmt.keep_together, fmt.keep_with_next = True, keep
        fmt.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
        return p

    def text(p, value, size=None, color='body', bold=False):
        run = p.add_run(value)
        run.font.name = theme['latin_font']
        run._element.rPr.rFonts.set(qn('w:eastAsia'), cjk)
        run.bold = bold
        run.font.size = Pt(size or theme['body_pt'])
        run.font.color.rgb = RGBColor.from_string(theme[color])

    p = para('Title', height=38, after=3, keep=True)
    text(p, data['name'], 26, 'ink', True)
    if 'target' in data:
        text(p, '\t'+data['target'], 14, 'accent', True)
    if 'contact' in data:
        text(para(after=5, keep=True), '   |   '.join(data['contact']), 10, 'secondary')
    if 'summary' in data:
        text(para(before=4, after=2), data['summary'])

    for section in data['sections']:
        p = para('Heading 1', before=12, after=5, height=22, keep=True)
        text(p, section['heading'], 13, 'accent', True)
        border = OxmlElement('w:pBdr')
        edge = OxmlElement('w:bottom')
        for k, v in [('val', 'single'), ('sz', '5'), ('space', '2'), ('color', theme['line'])]:
            edge.set(qn('w:'+k), v)
        border.append(edge)
        p._p.get_or_add_pPr().append(border)
        for item in section['entries']:
            points = item.get('bullets', [])
            p = para(before=7, after=2, height=19, keep=bool(points or 'detail' in item))
            text(p, item['title'], 11.5, 'ink', True)
            if 'role' in item:
                text(p, '    '+item['role'], 10.5, 'secondary')
            if 'date' in item:
                text(p, '\t'+item['date'], 10, 'secondary')
            if 'detail' in item:
                text(para(keep=bool(points)), item['detail'])
            for point in points:
                p = para('List Bullet', after=2)
                p.paragraph_format.left_indent = Pt(15)
                p.paragraph_format.first_line_indent = Pt(-15)
                text(p, point)
    doc.save(output)


def convert(source):
    office = (shutil.which('soffice') or shutil.which('libreoffice') or
              next((p for p in ['/Applications/LibreOffice.app/Contents/MacOS/soffice',
                    r'C:\Program Files\LibreOffice\program\soffice.exe'] if Path(p).is_file()), None))
    if not office:
        raise ValueError('PDF 需要 LibreOffice；可改用 --format docx 单独生成 Word。')
    root = source.parent
    env = os.environ.copy()
    if platform.system() == 'Darwin' and not env.get('FONTCONFIG_FILE'):
        # Headless builds may not discover the system CJK fonts on macOS.
        config = root/'fonts.conf'
        config.write_text('<fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir>'
                          '<dir>~/Library/Fonts</dir><cachedir prefix="relative">cache</cachedir>'
                          '</fontconfig>', encoding='utf-8')
        env['FONTCONFIG_FILE'] = str(config)
    subprocess.run([office, '-env:UserInstallation='+(root/'profile').as_uri(), '--headless',
                    '--convert-to', 'pdf', '--outdir', str(root), str(source)],
                   check=True, timeout=90, capture_output=True, env=env)
    if not source.with_suffix('.pdf').is_file():
        raise ValueError('LibreOffice 未生成 PDF，可改用 --format docx。')


def render(args):
    data = load(args.data)
    formats = ['docx', 'pdf'] if args.format == 'both' else [args.format]
    targets = {fmt: Path(str(args.output)+'.'+fmt) for fmt in formats}
    for target in targets.values():
        if os.path.lexists(target):
            raise ValueError(f'文件已存在，请换一个输出名称：{target}')
    with tempfile.TemporaryDirectory(prefix='career-grill-') as tmp:
        word = Path(tmp).resolve() / 'resume.docx'
        build(data, word, args.font)
        verify(data, word)
        if 'pdf' in targets:
            convert(word)
            verify(data, word.with_suffix('.pdf'), args.max_pages)
        for fmt, target in targets.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(word.with_suffix('.'+fmt).read_bytes())
            print(target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('data', type=Path)
    cli.add_argument('output', type=Path, help='输出路径前缀，不带扩展名')
    cli.add_argument('--format', choices=['both', 'docx', 'pdf'], default='both')
    cli.add_argument('--font', help='已安装的中文字体名')
    cli.add_argument('--max-pages', type=int, help='PDF 最大页数')
    args = cli.parse_args()
    if args.max_pages is not None and (args.max_pages < 1 or args.format == 'docx'):
        cli.error('页数上限必须为正数，且仅在生成 PDF 时可用。')
    try:
        render(args)
    except Exception as error:
        cli.error(str(error))
