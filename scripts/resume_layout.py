"""Editable Word layouts. See THIRD_PARTY.md for design sources."""
import platform
import unicodedata

from resume_templates import group_sections

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu, Mm, Pt, RGBColor


def element(tag, **attrs):
    node = OxmlElement('w:'+tag)
    for key, value in attrs.items():
        node.set(qn('w:'+key), str(value))
    return node


def rule(p, side, color, size=6, gap=3, style='single'):
    props = p._p.get_or_add_pPr()
    border = element('pBdr')
    border.append(element(side, val=style, sz=size, space=gap, color=color))
    props.insert_element_before(border, 'w:shd', 'w:tabs', 'w:spacing', 'w:ind')


def shade(p, color, inset=8):
    props = p._p.get_or_add_pPr()
    props.insert_element_before(element('shd', val='clear', fill=color), 'w:tabs', 'w:spacing', 'w:ind')
    p.paragraph_format.first_line_indent = Pt(inset)


def estimated_width(value, size):
    # Prefer an intentional line break to a stranded tab for long header text.
    return size * sum(1 if unicodedata.east_asian_width(c) in ('W', 'F') else 0.59 for c in value)


class Layout:
    def __init__(self, theme, cjk):
        self.t = theme
        fonts = theme['cjk_font']
        self.cjk = cjk or fonts.get(platform.system(), fonts['default'])
        self.doc = Document()
        self.doc.core_properties.author = self.doc.core_properties.comments = ''
        page = self.doc.sections[0]
        page.page_width, page.page_height = Mm(210), Mm(297)
        page.top_margin = page.bottom_margin = Mm(theme['vertical_mm'])
        page.left_margin = page.right_margin = Mm(theme['margin_mm'])
        self.width = Emu(page.page_width - page.left_margin - page.right_margin)
        self.area = self.doc
        self.line_width = self.width

    def para(self, before=0, after=0, height=None, keep=False, style='Normal', center=False):
        # Reuse the mandatory empty paragraph in a fresh Word table cell.
        if self.area is not self.doc and not self.area.paragraphs[-1].runs:
            p = self.area.paragraphs[-1]
            p.style = style
        else:
            p = self.area.add_paragraph(style=style)
        f = p.paragraph_format
        f.space_before, f.space_after = Pt(before), Pt(after)
        f.line_spacing = Pt(height or self.t['line_pt'])
        f.keep_together, f.keep_with_next = True, keep
        if center:
            f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            f.tab_stops.add_tab_stop(self.line_width, WD_TAB_ALIGNMENT.RIGHT)
        return p

    def text(self, p, value, size=None, color='body', bold=False, italic=False):
        run = p.add_run(value)
        run.font.name = self.t['latin_font']
        run._element.rPr.rFonts.set(qn('w:eastAsia'), self.cjk)
        run.bold, run.italic = bold, italic
        run.font.size = Pt(size or self.t['body_pt'])
        run.font.color.rgb = RGBColor.from_string(self.t.get(color, color))

    def columns(self, left, padding=5):
        table = self.doc.add_table(rows=0, cols=2)
        table.autofit = False
        table.columns[0].width = left
        table.columns[1].width = self.width - left
        margins = element('tblCellMar')
        for side in ('left', 'right'):
            margins.append(element(side, w=padding*20, type='dxa'))
        table._tbl.tblPr.insert_element_before(margins, 'w:tblLook')
        return table

    @staticmethod
    def paired_row(table):
        # A page break between two halves of a pair would interleave PDF text:
        # left-1, right-1, left-2, right-2. Move ordinary pairs as one unit.
        row = table.add_row()
        row._tr.get_or_add_trPr().append(element('cantSplit'))
        return row.cells

    def cell(self, area, padding=5, fill=None, edge=None):
        self.area = area
        self.line_width = Emu(area.width - Pt(2*padding))
        props = area._tc.get_or_add_tcPr()
        if edge:
            border = element('tcBorders')
            border.append(element(edge, val='single', sz=10, color=self.t['line']))
            props.append(border)
        if fill:
            props.append(element('shd', val='clear', fill=fill))

    def full(self):
        self.area, self.line_width = self.doc, self.width

    @staticmethod
    def portrait(p, photo):
        pic = p.add_run().add_picture(str(photo), width=Mm(26))
        if pic.height > Mm(34):
            pic.width = round(pic.width * Mm(34) / pic.height)
            pic.height = Mm(34)
        pic._inline.docPr.set('name', 'Portrait')
        pic._inline.docPr.set('descr', 'Portrait')
        for node in pic._inline.xpath('.//pic:cNvPr'):
            node.set('name', 'Portrait')

    def header(self, data, photo):
        kind = self.t['header']
        center = kind == 'center'
        dark = kind == 'banner'
        if photo:
            table = self.columns(self.width - Mm(33))
            self.area, portrait = self.paired_row(table)
            self.line_width = Emu(self.width - Mm(38))
            pp = portrait.paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            self.portrait(pp, photo)
        size = 29 if kind == 'stack' else 26
        name = self.para(height=size+14 if dark else size+10, keep=True, center=center)
        if dark:
            shade(name, self.t['ink'], 14)
        self.text(name, data['name'], size, 'FFFFFF' if dark else 'ink', True)
        if 'target' in data:
            needed = estimated_width(data['name'], size) + estimated_width(data['target'], 14)
            if kind in ('inline', 'banner') and needed + 44 < self.line_width.pt:
                if dark:
                    name.paragraph_format.tab_stops.clear_all()
                    name.paragraph_format.tab_stops.add_tab_stop(self.line_width - Pt(14), WD_TAB_ALIGNMENT.RIGHT)
                self.text(name, '\t'+data['target'], 14, 'FFFFFF' if dark else 'accent', True)
            else:
                target = self.para(height=23, keep=True, center=center)
                if dark:
                    shade(target, self.t['ink'], 14)
                self.text(target, data['target'], 13, 'FFFFFF' if dark else 'accent', True)
        if 'contact' in data:
            contact = self.para(before=0 if dark else 3, after=5, height=23 if dark else 17,
                                keep=True, center=center)
            if dark:
                shade(contact, self.t['accent'], 14)
            elif self.t['heading'] in ('marker', 'compact'):
                rule(contact, 'bottom', self.t['accent'], 11)
            self.text(contact, '   |   '.join(data['contact']), 10, 'FFFFFF' if dark else 'secondary')
        self.full()
        if 'summary' in data:
            self.text(self.para(before=9 if dark else 5, after=5), data['summary'])

    def heading(self, value):
        kind = self.t['heading']
        compact = kind == 'compact'
        p = self.para(before=8 if compact else 12, after=3 if compact else 5,
                      height=19 if compact else 22, keep=True, style='Heading 1')
        if kind == 'underline':
            rule(p, 'bottom', self.t['line'], 5, 2)
        elif kind == 'spread':
            rule(p, 'top', self.t['accent'], 16, 4)
        elif kind == 'overline':
            rule(p, 'top', self.t['line'], 7, 4)
        elif kind == 'marker':
            p.paragraph_format.left_indent = Pt(9)
            rule(p, 'left', self.t['accent'], 25, 6)
        elif kind == 'timeline':
            shade(p, self.t['accent'])
        elif kind == 'plain':
            rule(p, 'bottom', self.t['line'], 8, 2)
        self.text(p, value, 12 if compact else 13, 'FFFFFF' if kind == 'timeline' else 'accent', True)

    def entry(self, item):
        points = item.get('bullets', [])
        stack = (self.t['entry'] == 'stack' and 'role' in item
                 and any(k in item for k in ('date', 'bullets', 'detail')))
        compact = self.t['heading'] == 'compact'
        more = bool(points or 'detail' in item)
        p = self.para(before=4 if compact else 7, after=0 if stack else 2,
                      height=19, keep=stack or more)
        self.text(p, item['title'], 12 if stack else 11.5, 'ink', True)
        if stack:
            p = self.para(after=2, keep=more)
            self.text(p, item['role'], 10.5, 'accent', italic=self.t['heading'] == 'overline')
        elif 'role' in item:
            self.text(p, '    '+item['role'], 10.5, 'secondary', italic=self.t['heading'] == 'overline')
        if 'date' in item:
            needed = estimated_width(item['date'], 10) + estimated_width(item.get('role', ''), 10.5)
            if not stack:
                needed += estimated_width(item['title'], 11.5)
            if needed + 30 > self.line_width.pt:
                p.paragraph_format.keep_with_next = True
                p = self.para(after=2, keep=more)
                self.text(p, item['date'], 10, 'secondary')
            else:
                self.text(p, '\t'+item['date'], 10, 'secondary')
        self.details(item)

    def details(self, item):
        points = item.get('bullets', [])
        compact = self.t['heading'] == 'compact'
        if 'detail' in item:
            self.text(self.para(keep=bool(points)), item['detail'])
        for point in points:
            p = self.para(after=1 if compact else 2, style='List Bullet')
            p.paragraph_format.left_indent = Pt(15)
            p.paragraph_format.first_line_indent = Pt(-15)
            self.text(p, point)

    def sections(self, sections):
        for section in sections:
            self.heading(section['heading'])
            for item in section['entries']:
                self.entry(item)

    def short_section(self, section, dark=False):
        # Short credentials are stacked rather than tab-aligned in narrow cells.
        ink, accent, body = ('FFFFFF', 'D5BDFD', 'F3EFFB') if dark else ('ink', 'accent', 'body')
        p = self.para(before=24 if dark else 11, height=24, after=6, keep=True, style='Heading 1')
        rule(p, 'bottom', '8463A3' if dark else '97C9BD', 5, 2)
        self.text(p, section['heading'], 13, accent, True)
        for item in section['entries']:
            self.text(self.para(before=8, keep=len(item) > 1), item['title'], 11, ink, True)
            for key in ('role', 'date', 'detail'):
                if key in item:
                    self.text(self.para(height=18), item[key], 10, accent if key == 'date' else body)
        self.area.paragraphs[-1].paragraph_format.space_after = Pt(10)

    def panel(self, data, photo, side, main):
        # Slate: a single splittable row, not floating text boxes. The two cells
        # can continue onto later pages without overlapping the page margins.
        row = self.columns(Mm(67), 13).add_row()
        row.height = Mm(256)  # minimum, never clip longer content
        left, right = row.cells
        self.cell(left, 13, fill=self.t['ink'])
        if photo:
            p = self.para(before=14)
            p.paragraph_format.line_spacing = 1.0
            self.portrait(p, photo)
        self.text(self.para(before=23, height=42), data['name'], 26, 'FFFFFF', True)
        if 'target' in data:
            self.text(self.para(height=21, after=9), data['target'], 13, 'D5BDFD', True)
        for value in data.get('contact', []):
            self.text(self.para(height=18), value, 9.5, 'F5EEFF')
        if 'summary' in data:
            p = self.para(before=24, height=19)
            rule(p, 'top', '8463A3', 5, 7)
            self.text(p, data['summary'], 10, 'F3EFFB')
        for section in side:
            self.short_section(section, dark=True)
        left.paragraphs[-1].paragraph_format.space_after = Pt(16)
        self.cell(right, 13)
        self.sections(main)
        self.full()

    def campus(self, side, main):
        # Vertex: keep each education / skills group intact in a two-up band.
        if side:
            table = self.columns(self.width // 2, 12)
            left, right = self.paired_row(table)
            if len(side) == 1:
                left = left.merge(right)
            for i, section in enumerate(side):
                self.cell((left, right)[i], 12, fill=self.t['line'] if i == 0 else 'EFF7F6')
                self.short_section(section)
            self.full()
        self.sections(main)

    def timeline(self, sections):
        # Gazette's date gutter with Timeline's continuous spine.
        for section in sections:
            self.heading(section['heading'])
            table = self.columns(Mm(43), 8)
            for item in section['entries']:
                left, right = table.add_row().cells
                self.cell(left, 8, edge='right')
                p = self.para(before=7, height=19)
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                if 'date' in item:
                    self.text(p, item['date'], 9.5, 'secondary')
                self.text(p, '  •', 11, 'accent', True)
                self.cell(right, 8)
                self.entry({k: v for k, v in item.items() if k != 'date'})
            self.full()

    def margin(self, sections):
        # Executive's narrow label track, adapted to long publication lists.
        table = self.columns(Mm(34), 8)
        for section in sections:
            left, right = table.add_row().cells
            self.cell(left, 8, edge='top')
            p = self.para(before=8, height=20, style='Heading 1')
            self.text(p, section['heading'], 13, 'accent', True)
            self.cell(right, 8, edge='top')
            for item in section['entries']:
                self.entry(item)
            right.paragraphs[-1].paragraph_format.space_after = Pt(12)
        self.full()

    def ledger(self, data, photo, sections):
        # Split identity and contact block. Each job gets a compact fact column
        # facing a wider column dedicated to outcomes.
        left, right = self.paired_row(self.columns(self.width // 2))
        self.cell(left)
        self.text(self.para(height=40), data['name'], 30, 'ink', True)
        if 'target' in data:
            self.text(self.para(height=22), data['target'], 13, 'accent', True)
        self.cell(right)
        if photo:
            p = self.para()
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            self.portrait(p, photo)
        for contact in data.get('contact', []):
            p = self.para()
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            self.text(p, contact, 10, 'secondary')
        self.full()
        if 'summary' in data:
            p = self.para(before=15, after=6, height=20)
            rule(p, 'top', self.t['ink'], 16, 7)
            self.text(p, data['summary'], 11.5, 'ink')
        for section in sections:
            self.heading(section['heading'])
            table = self.columns(Mm(49), 7)
            for item in section['entries']:
                left, right = self.paired_row(table)
                if not ('detail' in item or 'bullets' in item):
                    self.cell(left.merge(right), 7)
                    self.entry(item)
                    continue
                self.cell(left, 7, fill='F5F2ED')
                self.text(self.para(before=5, height=19), item['title'], 11.5, 'ink', True)
                if 'role' in item:
                    self.text(self.para(), item['role'], 10, 'accent')
                if 'date' in item:
                    self.text(self.para(), item['date'], 9.5, 'secondary')
                left.paragraphs[-1].paragraph_format.space_after = Pt(5)
                self.cell(right, 7)
                self.details(item)
                right.paragraphs[0].paragraph_format.space_before = Pt(5)
                right.paragraphs[-1].paragraph_format.space_after = Pt(5)
            self.full()

    def spread(self, sections):
        # Vertex variation: two equal tracks, paired by section, in reading order.
        # Give long sections the full width rather than interleaving two long
        # columns across pages. Estimate line count conservatively at half width.
        def fits(section):
            lines = 0
            for item in section['entries']:
                for key, value in item.items():
                    for part in (value if key == 'bullets' else [value]):
                        lines += 1 + estimated_width(part, 12) // 210
            return lines <= 32

        table = self.columns(self.width // 2, 10)
        i = 0
        while i < len(sections):
            if i + 1 < len(sections) and fits(sections[i]) and fits(sections[i+1]):
                for cell, section in zip(self.paired_row(table), sections[i:i+2]):
                    self.cell(cell, 10)
                    self.sections([section])
                i += 2
            else:
                left, right = table.add_row().cells
                self.cell(left.merge(right), 10)
                self.sections([sections[i]])
                i += 1
        self.full()

    def save(self, data, output, photo=None):
        layout = self.t['layout']
        side, main = group_sections(data['sections'], layout)
        if layout == 'panel':
            self.panel(data, photo, side, main)
        elif layout == 'ledger':
            self.ledger(data, photo, main)
        else:
            self.header(data, photo)
            if layout == 'campus':
                self.campus(side, main)
            elif layout == 'timeline':
                self.timeline(main)
            elif layout == 'margin':
                self.margin(main)
            elif layout == 'spread':
                self.spread(main)
            elif layout == 'single':
                self.sections(main)
            else:
                raise ValueError(f'未知布局：{layout}')
        self.doc.save(output)
