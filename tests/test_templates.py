"""Offline regression tests; set CAREER_GRILL_TEST_PDF=1 to run LibreOffice."""
import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from zipfile import ZipFile

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from render_resume import build, convert
from resume_templates import TEMPLATES
from validate_resume import load, normalize, verify
from parse_resume import extract

FIXTURES = ROOT / 'tests' / 'fixtures'
PDF = unittest.skipUnless(os.getenv('CAREER_GRILL_TEST_PDF') == '1', 'Optional LibreOffice tests')


def fields(data):
    if isinstance(data, str):
        yield data
    else:
        for value in (data.values() if isinstance(data, dict) else data):
            yield from fields(value)


class Templates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.sample = load(FIXTURES / 'zh.json')

    def render(self, data, slug, pdf=False):
        source = copy.deepcopy(data)
        path = self.root / (slug + '.docx')
        build(data, path, None, slug)
        self.assertEqual(data, source)
        if pdf:
            convert(path)
            path = path.with_suffix('.pdf')
        verify(source, path, template=slug)
        # Check the raw input too, independently of layout-specific reading order.
        actual = normalize(''.join(extract(path)[0])).replace('|', '')
        self.assertEqual(Counter(actual), Counter(normalize(''.join(fields(source)))))
        return path

    def test_all_formats_in_word(self):
        for slug in TEMPLATES:
            with self.subTest(template=slug):
                self.render(load(FIXTURES / (slug[:2]+'.json')), slug)
                self.render({'name': '示例', 'sections': [
                    {'heading': '教育背景', 'entries': [{'title': '学校'}]}]}, slug)

    def test_structural_differences(self):
        def doc(slug):
            return Document(self.render(self.sample, slug))
        for slug in ('zh-classic', 'zh-minimal', 'en-professional'):
            self.assertFalse(doc(slug).tables)
        panel = doc('zh-creative').tables[0]
        self.assertIn('专业技能', panel.cell(0, 0).text)
        self.assertIn('工作经历', panel.cell(0, 1).text)
        timeline = doc('zh-business').tables[0]
        self.assertIn('2023.07', timeline.cell(0, 0).text)
        self.assertIn('澄湾', timeline.cell(0, 1).text)
        cards = doc('zh-graduate').tables[0]
        self.assertIn('教育背景', cards.cell(0, 0).text)
        self.assertIn('专业技能', cards.cell(0, 1).text)
        spread = doc('zh-editorial').tables[0]
        self.assertIn('工作经历', spread.cell(0, 0).text)
        self.assertIn('代表项目', spread.cell(0, 1).text)
        self.assertEqual('工作经历', doc('zh-academic').tables[0].cell(0, 0).text)
        ledger = doc('zh-executive').tables[1]
        self.assertIn('澄湾', ledger.cell(0, 0).text)
        self.assertIn('走访', ledger.cell(0, 1).text)

    def test_detect_wrong_order_or_changed_text(self):
        path = self.render(self.sample, 'zh-business')
        with self.assertRaises(ValueError):
            verify(self.sample, path, template='zh-classic')
        self.sample['sections'][0]['entries'].reverse()
        with self.assertRaises(ValueError):
            verify(self.sample, path, template='zh-business')
        self.sample['sections'][0]['entries'].reverse()
        self.sample['name'] = '其他姓名'
        with self.assertRaises(ValueError):
            verify(self.sample, path, template='zh-business')

    def test_cli_defaults_rejection_and_overwrite(self):
        cmd = [sys.executable, '-B', str(ROOT / 'scripts' / 'render_resume.py'),
               str(FIXTURES / 'zh.json'), str(self.root / 'result'), '--format', 'docx']
        self.assertNotEqual(subprocess.run(cmd + ['--template', '../no'], capture_output=True).returncode, 0)
        subprocess.run(cmd, check=True, capture_output=True)
        original = self.root / 'result.docx'
        with ZipFile(original) as a, ZipFile(self.render(self.sample, 'zh-classic')) as b:
            self.assertEqual(a.read('word/document.xml'), b.read('word/document.xml'))
        before = original.read_bytes()
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(original.read_bytes(), before)

    @PDF
    def test_pdf(self):
        for slug in TEMPLATES:
            with self.subTest(template=slug):
                self.render(load(FIXTURES / (slug[:2]+'.json')), slug, pdf=True)

    @PDF
    def test_page_breaks_and_page_limit(self):
        self.sample['sections'] *= 4
        for slug in ('zh-creative', 'zh-editorial', 'zh-executive'):
            with self.subTest(template=slug):
                pdf = self.render(self.sample, slug, pdf=True)
                with self.assertRaisesRegex(ValueError, '超过'):
                    verify(self.sample, pdf, limit=1, template=slug)
