"""Template selection and the reading order shared by export and verification."""
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
TEMPLATES = {p.stem: p for p in sorted((ASSETS / 'templates').glob('*.json'))}


def theme_for(template):
    return json.loads(TEMPLATES[template].read_text('utf-8'))


EDUCATION = {'教育背景', '教育经历', '教育', '学历', 'education', 'academic background'}
SUPPORT = {'专业技能', '技能', '技能特长', '个人技能', '技术栈', '核心技能', '语言能力', '语言',
           '证书', '资质证书', '荣誉奖项', 'skills', 'technical skills', 'languages', 'certifications'}


def group_sections(sections, layout):
    """Partition whole sections only. Do not put long narratives in a narrow rail."""
    if layout not in ('panel', 'campus'):
        return [], sections
    side, main = [], []
    for section in sections:
        key = section['heading'].lower()
        entries = section['entries']
        short = (len(entries) <= 4 and not any(e.get('bullets') for e in entries)
                 and sum(len(v) for e in entries for v in e.values()) <= 180)
        if key in EDUCATION | SUPPORT and short and len(side) < 2:
            side.append(section)
        else:
            main.append(section)
    if layout == 'campus':
        side.sort(key=lambda section: section['heading'].lower() not in EDUCATION)
    elif not main:
        main.append(side.pop())
    return side, main
