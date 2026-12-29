"""Generate an editable A4 resume from JSON. Never overwrite an existing file."""
import argparse
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from resume_templates import TEMPLATES, theme_for
from validate_resume import load, verify

try:
    from resume_layout import Layout
except ImportError:
    raise SystemExit('生成简历需要 python-docx。请使用带依赖的 Python。')


def build(data, output, cjk, template='zh-classic', photo=None):
    Layout(theme_for(template), cjk).save(data, output, photo)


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
                   check=True, timeout=90, capture_output=True, env=env, cwd=root)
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
        build(data, word, args.font, args.template, args.photo)
        verify(data, word, template=args.template)
        if 'pdf' in targets:
            convert(word)
            verify(data, word.with_suffix('.pdf'), args.max_pages, args.template)
        for fmt, target in targets.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(word.with_suffix('.'+fmt).read_bytes())
            print(target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    cli.add_argument('--template', choices=TEMPLATES, default='zh-classic', help='模板，默认 zh-classic')
    cli.add_argument('--photo', type=Path, help='可选：本人指定的本地证件照（PNG 或 JPEG）')
    cli.add_argument('--list-templates', action='version', version='\n'.join(
        f"{slug}  {theme_for(slug)['label']}" for slug in TEMPLATES))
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
