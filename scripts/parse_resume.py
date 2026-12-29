"""Extract local resume text, preserving page boundaries and flagging omissions."""
import argparse
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


def docx_text(path, warnings):
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with zipfile.ZipFile(path) as archive:
        parts = [n for n in archive.namelist() if n.endswith('.xml')]
        order = (sorted(n for n in parts if n.startswith('word/header')) +
                 ['word/document.xml'] + sorted(n for n in parts if n.startswith('word/footer')))
        lines = []
        for part in order:
            root = ET.fromstring(archive.read(part))
            if any(e.tag in {ns+'drawing', ns+'pict', ns+'txbxContent', ns+'ins', ns+'del', ns+'object'} for e in root.iter()):
                warnings.append('含图形、文本框或修订，请对照原文件核实内容。')
            if root.find('.//'+ns+'tbl') is not None:
                warnings.append('表格已按单元格顺序展开，核对日期、职位与机构的对应关系。')
            # A text box can contain nested paragraphs; traverse the XML only once.
            text = ''.join(e.text or '' if e.tag == ns+'t' else '\n' if e.tag in
                           {ns+'p', ns+'br', ns+'cr'} else '\t' if e.tag == ns+'tab' else ''
                           for e in root.iter())
            lines.extend(s.strip() for s in text.splitlines() if s.strip())
    return ['\n'.join(lines)]


def extract(path):
    ext, warnings = path.suffix.lower(), []
    if ext == '.docx':
        pages = docx_text(path, warnings)
    elif ext == '.pdf':
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError('读取 PDF 需要 pypdf。') from None
        pdf = PdfReader(path)
        if pdf.is_encrypted and not pdf.decrypt(''):
            raise ValueError('文件受密码保护，请提供可读取的副本。')
        pages = [(p.extract_text() or '').strip() for p in pdf.pages]
        for i, page in enumerate(pages, 1):
            if len(page) < 30 or '\ufffd' in page or re.search(r'([\u3400-\u9fff])\1{5,}', page):
                warnings.append(f'第 {i} 页文字过少或乱码，核对原图，必要时用本地 OCR。')
    elif ext in {'.txt', '.md'}:
        pages = [path.read_text(encoding='utf-8-sig')]
    else:
        raise ValueError('仅接受 DOCX、PDF、UTF-8 TXT 或 Markdown。')
    if not any(p.strip() for p in pages):
        raise ValueError('没有可提取文字；请查看原件，扫描件需本地 OCR。')
    return pages, list(dict.fromkeys(warnings))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    args = cli.parse_args()
    try:
        pages, warnings = extract(args.source)
    except Exception as error:
        cli.error(str(error))
    for warning in warnings:
        print('注意：'+warning, file=sys.stderr)
    print('\n\f\n'.join(pages))
