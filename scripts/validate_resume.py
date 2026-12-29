"""Check resume data and compare exported text with the approved content."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

from parse_resume import extract
from resume_templates import ASSETS, TEMPLATES, group_sections, theme_for

SCHEMA = json.loads((ASSETS / 'resume.schema.json').read_text('utf-8'))


def check(value, rule, key='resume'):
    # Only the subset used by resume.schema.json, to avoid a runtime dependency.
    if '$ref' in rule:
        rule = SCHEMA['$defs'][rule['$ref'].split('/')[-1]]
    kind = rule['type']
    if kind == 'object':
        if not isinstance(value, dict):
            raise ValueError(f'{key}: 需要对象')
        unknown = value.keys() - rule['properties'].keys()
        missing = set(rule['required']) - value.keys()
        if unknown or missing:
            raise ValueError(f'{key}: 未知字段 {sorted(unknown)}，缺少字段 {sorted(missing)}')
        for k, item in value.items():
            check(item, rule['properties'][k], f'{key}.{k}')
    elif kind == 'array':
        if not isinstance(value, list) or len(value) < rule['minItems']:
            raise ValueError(f'{key}: 需要非空数组')
        for i, item in enumerate(value):
            check(item, rule['items'], f'{key}[{i}]')
    elif (not isinstance(value, str) or not re.fullmatch(rule['pattern'], value)
          or re.search(r'[\x00-\x1f\ufffd]|待填写|待补充|待确认|\{\{|\bTODO\b', value)):
        raise ValueError(f'{key}: 请使用单行正文，不留空白、控制字符或待填标记')


def load(path):
    data = json.loads(path.read_text('utf-8-sig'))
    check(data, SCHEMA)
    if 'contact' not in data:
        print('注意：未列联系方式，请确认是否为匿名稿或草稿。')
    return data


def expected(data, template='zh-classic'):
    layout = theme_for(template)['layout']
    yield data['name']
    yield data.get('target', '')
    sep = '\n' if layout in ('panel', 'ledger') else '   |   '
    yield sep.join(data.get('contact', []))
    yield data.get('summary', '')
    side, main = group_sections(data['sections'], layout)
    for section in side + main:
        yield section['heading']
        for entry in section['entries']:
            if layout == 'timeline':
                yield entry.get('date', '')
            yield entry['title']
            yield entry.get('role', '')
            if layout != 'timeline':
                yield entry.get('date', '')
            yield entry.get('detail', '')
            yield from entry.get('bullets', [])


def normalize(text):
    return re.sub(r'[\s•\uf0b7\u00ad]', '', unicodedata.normalize('NFKC', text))


def verify(data, file, limit=None, template='zh-classic'):
    if file.suffix.lower() not in ('.pdf', '.docx'):
        raise ValueError('仅校验 DOCX 或 PDF 成品')
    pages, warnings = extract(file)
    label = file.suffix.upper()[1:]
    if label == 'PDF':
        if any(not normalize(page) for page in pages):
            raise ValueError('PDF 含空白页')
        if limit is not None and len(pages) > limit:
            raise ValueError(f'PDF 共 {len(pages)} 页，超过 {limit} 页限制，请精简后重试。')
        label += f' {len(pages)} 页'
    actual = normalize(''.join(pages))
    offset = 0
    for i, line in enumerate(expected(data, template), 1):
        part = normalize(line)
        if not actual.startswith(part, offset):
            raise ValueError(f'{label} 第 {i} 个内容字段附近文字或顺序不符，核对原始数据和渲染结果')
        offset += len(part)
    if offset != len(actual):
        raise ValueError(f'{label} 尾部含额外文本')
    print(f'{label}：文字与顺序一致。', *warnings)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('data', type=Path)
    cli.add_argument('files', type=Path, nargs='*')
    cli.add_argument('--template', choices=TEMPLATES, default='zh-classic')
    cli.add_argument('--max-pages', type=int)
    args = cli.parse_args()
    try:
        data = load(args.data)
        print('数据结构有效。')
        for path in args.files:
            verify(data, path, args.max_pages, args.template)
    except Exception as error:
        cli.error(str(error))
