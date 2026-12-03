#!/usr/bin/env python3
"""manual_gr.py (DOC-8): builds the printed Greek user manual and the A3 pages of the ER.

    python sql/tools/manual_gr.py            # build/docx/MDMS-Cy_Egxeiridio_Xristi.docx and build/docx/MDMS-Cy_ER_A3.pdf

Source text: docs/26-egxeiridio-xristi.md (written by hand, in Greek). The script fills in three generated parts:
  {{ER}}          the final ER: an overview with a grid, then one page per grid cell (from the ERDPlus export);
  {{DICTIONARY}}  the data dictionary in Greek: structure from sql/create.sql (parsed by dictionary.py), Greek
                  purposes and meanings from dictionary_gr.py;
  {{PROCEDURES}}  every page of sources/ with its menu entry and the procedures it calls.
Figures and tables are numbered, every chapter starts on a new page, and the contents list gets page numbers
(the document is laid out once with LibreOffice to find them; Word may differ by a page at most).
The A3 PDF holds the same ER grid at a size that can be read (about 1.5 mm letters): print it on A3, landscape.
Needs pandoc, python-docx and Pillow; LibreOffice (soffice) only for the page numbers of the contents list.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = os.path.join(ROOT, 'docs', '26-egxeiridio-xristi.md')
BUILD = os.path.join(ROOT, 'build', 'manual_gr')
OUT_DIR = os.path.join(ROOT, 'build', 'docx')
DOCX_NAME = 'MDMS-Cy_Egxeiridio_Xristi.docx'
A3_NAME = 'MDMS-Cy_ER_A3.pdf'
ER_FULL = os.path.join(ROOT, 'docs', 'img', 'er', 'erdplus', 'er-full.png')
ER_COLS, ER_ROWS, ER_OVERLAP = 4, 3, 160          # grid of the detailed ER pages (pixels of er-full.png)
HEADER_LEFT, HEADER_RIGHT = 'ΕΠΛ342 Βάσεις Δεδομένων · MDMS-Cy', 'Ομάδα 12 · Χειμερινό 2026'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


# ---------------------------------------------------------------- data dictionary (Greek)
def load_dictionary():
    sys.path.insert(0, os.path.join(ROOT, 'sql', 'tools'))
    import dictionary as d                       # parse_tables, parse_triggers, parse_indexes, key_text, AREAS
    import dictionary_gr as g
    sql = open(os.path.join(ROOT, 'sql', 'create.sql'), encoding='utf-8').read()
    return d, g, d.parse_tables(sql)[0], d.parse_triggers(sql), d.parse_indexes(sql)


def meaning_gr(g, table, col, t):
    if (table, col) in g.MEANING_T_GR:
        return g.MEANING_T_GR[(table, col)]
    if col in g.MEANING_C_GR:
        return g.MEANING_C_GR[col]
    for _, cols, tgt, _tc, _c in t['fks']:
        if cols == [col]:
            return f'Ξένο κλειδί στο {tgt}' + (' (ίδιος πίνακας).' if tgt == table else '.')
    for _, cols, tgt, _tc, _c in t['fks']:
        if col in cols:
            return f'Μέρος του ξένου κλειδιού στο {tgt}.'
    if col in t['pk'] and len(t['pk']) == 1:
        return 'Πρωτεύον κλειδί.'
    raise SystemExit(f'no Greek meaning for {table}.{col}: add it to dictionary_gr.py')


def dictionary_md():
    d, g, tables, triggers, indexes = load_dictionary()
    order = [n for ns in d.AREAS.values() for n in ns]
    if set(order) != set(tables) or set(tables) != set(g.PURPOSE_GR):
        raise SystemExit('dictionary_gr.py or dictionary.py AREAS is out of date with create.sql')
    trg, idx = {}, {}
    for name, tbl, ev in triggers:
        trg.setdefault(tbl, []).append((name, ev))
    for name, tbl, cols, where in indexes:
        idx.setdefault(tbl, []).append((name, cols, where))
    esc = d.esc
    out = []
    w = out.append
    for i, (area, names) in enumerate(d.AREAS.items(), 1):
        w(f'## 8.{i} {g.AREA_GR[area]}\n')
        for n in names:
            t = tables[n]
            w(f'### {n}\n')
            w(g.PURPOSE_GR[n] + '\n')
            w('| Στήλη | Τύπος | Null | Κλειδί | Σημασία |')
            w('|---|---|---|---|---|')
            for c in t['cols']:
                typ = c['type'] + (' IDENTITY' if c['identity'] else '')
                w(f"| `{c['name']}` | {typ} | {'ναι' if c['null'] else 'όχι'} | {d.key_text(c['name'], t)} | "
                  f"{esc(meaning_gr(g, n, c['name'], t))} |")
            w('')
            notes = []
            defaults = [(c['name'], c['default']) for c in t['cols'] if c['default']]
            if defaults:
                notes.append('**Προεπιλογές:** ' + '; '.join(f'`{a}` = `{esc(b)}`' for a, b in defaults))
            if len(t['pk']) > 1:
                notes.append('**Πρωτεύον κλειδί:** (' + ', '.join(t['pk']) + ')')
            for _, cols, tgt, tcols, casc in t['fks']:
                if len(cols) > 1:
                    notes.append(f"**Ξένο κλειδί:** ({', '.join(cols)}) → {tgt} ({', '.join(tcols)})"
                                 + (', διαγραφή σε αλυσίδα' if casc else ''))
            cc = [', '.join(cols) + f' → {tgt}' for _, cols, tgt, _tc, casc in t['fks'] if casc and len(cols) == 1]
            if cc:
                notes.append('**Διαγραφή σε αλυσίδα:** ' + '; '.join(cc))
            for _cn, cols in t['uniques']:
                if len(cols) > 1:
                    notes.append(f"**Μοναδικό:** ({', '.join(cols)})")
            for cname, cols, where in idx.get(n, []):
                notes.append(f'**Μοναδικό ευρετήριο** `{cname}` στο ({cols}) όταν {where.strip()}: το πολύ μία ανοιχτή γραμμή.')
            if t['checks']:
                notes.append('**Έλεγχοι CHECK:** ' + ', '.join(f'`{c}`' for c, _ in t['checks']))
            for tn, ev in trg.get(n, []):
                notes.append(f'**Trigger** `{tn}` (μετά από {ev.strip().lower()}): {g.TRIGGER_GR.get(tn, "")}')
            for note in notes:
                w('- ' + note)
            w('')
    return '\n'.join(out)


# ---------------------------------------------------------------- procedures per page
ROLE_GR = {'consumer': 'Καταναλωτής', 'technician': 'Τεχνικός', 'operator': 'Operator', 'admin': 'Admin',
           'dso': 'DSO', 'tso': 'TSO', 'supplier': 'Supplier', 'aggregator': 'Aggregator'}


def procedures_md():
    src = os.path.join(ROOT, 'sources')
    rows = []
    shared = {}
    for f in glob.glob(os.path.join(src, '*', '_*.php')):          # shared views included by several pages
        shared[os.path.basename(f)] = sorted(set(re.findall(r"call_proc\('([a-z_]+)'", open(f, encoding='utf-8').read())))

    def procs_of(text):
        p = set(re.findall(r"call_proc\('([a-z_]+)'", text))
        for inc, ps in shared.items():
            if inc in text:
                p.update(ps)
        return sorted(p)

    public = [('login.php', 'Σύνδεση'), ('register_consumer.php', 'Εγγραφή καταναλωτή'),
              ('register_technician.php', 'Εγγραφή τεχνικού'), ('profile.php', 'Προφίλ')]
    for name, label in public:
        text = open(os.path.join(src, name), encoding='utf-8').read()
        rows.append(('Όλοι', f'«{label}»', f'`{name}`', procs_of(text)))
    for role in ROLE_GR:
        for f in sorted(glob.glob(os.path.join(src, role, '*.php'))):
            if os.path.basename(f).startswith('_'):
                continue
            text = open(f, encoding='utf-8').read()
            m = re.search(r'MENU:\s*([^\n*]+?)\s*(?:\*/|-->|\n)', text)
            label = m.group(1).strip() if m else os.path.basename(f)
            rows.append((ROLE_GR[role], f'«{label}»', f'`{role}/{os.path.basename(f)}`', procs_of(text)))
    out = ['Table: Σελίδες και αποθηκευμένες διαδικασίες.', '', '| Ρόλος | Σελίδα | Αρχείο | Διαδικασίες |', '|---|---|---|---|']
    for role, label, fname, procs in rows:
        out.append(f"| {role} | {label} | {fname} | {', '.join('`' + p + '`' for p in procs) or '-'} |")
    n_procs = len({p for r in rows for p in r[3]})
    out.append('')
    out.append(f'Οι {len(rows)} σελίδες καλούν συνολικά {n_procs} διαφορετικές διαδικασίες.')
    return '\n'.join(out)


# ---------------------------------------------------------------- ER pages
def er_images():
    """Overview with the grid drawn on it, one image per non-empty grid cell, and the A3 PDF pages."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    os.makedirs(BUILD, exist_ok=True)
    im = Image.open(ER_FULL).convert('L')
    box = ImageOps.invert(im).getbbox()
    im = im.crop(box)
    im = im.point(lambda v: 255 if v > 248 else int(v * 0.35))      # thin light-grey lines become dark for print
    W, H = im.size
    cw, ch = (W + (ER_COLS - 1) * ER_OVERLAP) // ER_COLS, (H + (ER_ROWS - 1) * ER_OVERLAP) // ER_ROWS
    font = ImageFont.truetype(FONT, 90)
    small = ImageFont.truetype(FONT, 46)
    cells = []
    for r in range(ER_ROWS):
        for c in range(ER_COLS):
            x0 = min(c * (cw - ER_OVERLAP), W - cw)
            y0 = min(r * (ch - ER_OVERLAP), H - ch)
            tile = im.crop((x0, y0, x0 + cw, y0 + ch))
            ink = sum(1 for v in tile.resize((400, 280)).tobytes() if v < 200)
            name = 'ABCD'[c] + str(r + 1)
            cells.append((name, (x0, y0, x0 + cw, y0 + ch), tile, ink))
    keep = [x for x in cells if x[3] > 3]                     # leave out only cells with nothing drawn in them
    # overview with the grid
    ov = im.convert('RGB')
    dr = ImageDraw.Draw(ov)
    for name, (x0, y0, x1, y1), _t, ink in cells:
        if ink <= 3:
            continue
        dr.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), outline=(200, 30, 30), width=10)
        dr.text((x0 + 40, y0 + 30), name, fill=(200, 30, 30), font=font)
    ov_path = os.path.join(BUILD, 'er-overview.png')
    o2 = ov.copy()
    o2.thumbnail((5200, 5200))
    o2.save(ov_path, optimize=True)
    pages = []
    for name, rect, tile, _ink in keep:
        p = os.path.join(BUILD, f'er-{name}.png')
        t = tile.rotate(90, expand=True)                       # landscape cell on a portrait A4 page
        t.save(p, optimize=True)
        pages.append((name, p))
    # A3 landscape PDF, 200 dpi: overview first, then each cell at about 1:1 (letters about 1.5 mm high)
    a3w, a3h = 3307, 2339
    sheets = []

    def sheet(img, title):
        s = Image.new('RGB', (a3w, a3h), 'white')
        d = ImageDraw.Draw(s)
        d.text((60, 30), title, fill='black', font=small)
        d.text((a3w - 60, 30), 'MDMS-Cy · Τελικό διάγραμμα ER · Ομάδα 12', fill='black', font=small, anchor='ra')
        img = img.convert('RGB')
        sc = min((a3w - 120) / img.width, (a3h - 140) / img.height, 1.0)
        img = img.resize((int(img.width * sc), int(img.height * sc)), Image.LANCZOS)
        s.paste(img, ((a3w - img.width) // 2, 110 + (a3h - 140 - img.height) // 2))
        return s
    sheets.append(sheet(ov, 'Επισκόπηση και τμήματα του διαγράμματος'))
    for name, rect, tile, _ink in keep:
        sheets.append(sheet(tile, f'Τμήμα {name} (τα τμήματα επικαλύπτονται λίγο στις άκρες)'))
    os.makedirs(OUT_DIR, exist_ok=True)
    a3 = os.path.join(OUT_DIR, A3_NAME)
    sheets[0].save(a3, save_all=True, append_images=sheets[1:], resolution=200)
    return ov_path, pages, a3


def er_md(ov_path, pages):
    out = [f'![Ολόκληρο το διάγραμμα ER, χωρισμένο σε τμήματα (με κόκκινο)]({ov_path}){{width=16.5cm}}', '',
           'Στο Α4 τα γράμματα του ολόκληρου διαγράμματος είναι πολύ μικρά, γι\' αυτό το διάγραμμα χωρίζεται σε τμήματα. '
           'Οι επόμενες σελίδες δείχνουν κάθε τμήμα σε όλη τη σελίδα (γυρισμένο). Τα ίδια τμήματα, σε μέγεθος που '
           'διαβάζεται άνετα, είναι τυπωμένα σε **χαρτί Α3** και επισυνάπτονται στο εγχειρίδιο (αρχείο `MDMS-Cy_ER_A3.pdf`).', '']
    for name, p in pages:
        out += ['\\newpage', '', f'![Τμήμα {name} του διαγράμματος ER]({p}){{height=23.5cm}}', '']
    return '\n'.join(out)


# ---------------------------------------------------------------- Markdown -> docx
def build_markdown(contents_pages=None):
    text = open(SRC, encoding='utf-8').read()
    text = re.sub(r'(?s)\A# 26\.[^\n]*\n.*?(?=^# Σύνοψη)', '', text, flags=re.M)   # repo title, menu link, status note
    ov, pages, a3 = er_images()
    text = text.replace('{{ER}}', er_md(ov, pages))
    text = text.replace('{{DICTIONARY}}', dictionary_md())
    text = text.replace('{{PROCEDURES}}', procedures_md())
    text = re.sub(r'\]\((img/[^)]+)\)', lambda m: '](' + os.path.join(ROOT, 'docs', m.group(1)).replace(os.sep, '/') + ')', text)
    # numbered figures and tables
    n = {'f': 0, 't': 0}

    def fig(m):
        n['f'] += 1
        return f'![Σχήμα {n["f"]}: {m.group(1)}]('
    text = re.sub(r'!\[([^\]]+)\]\(', fig, text)

    def tab(m):
        n['t'] += 1
        return f'Table: Πίνακας {n["t"]}: {m.group(1)}'
    text = re.sub(r'(?m)^Table: (.+)$', tab, text)
    # contents list (chapter and section headings), with page numbers when known
    heads = re.findall(r'(?m)^(#{1,2}) (.+)$', text)
    toc = ['**Περιεχόμενα**', '']
    for level, title in heads:
        page = (contents_pages or {}).get(title)
        indent = '' if level == '#' else '    '
        toc.append(f'{"@@TOC2@@" if indent else "@@TOC1@@"}{title}@@PAGE@@{page or ""}')
        toc.append('')
    head = ('---\ntitle: "MDMS-Cy"\nsubtitle: "Εγχειρίδιο χρήσης (User manual)"\n'
            'author: "ΕΠΛ342 Βάσεις Δεδομένων, Φάση Β · Ομάδα 12"\ndate: "Δεκέμβριος 2026"\nlang: el-GR\n---\n\n')
    body = '\\newpage\n\n' + '\n'.join(toc) + '\n\n' + text
    body = body.replace('\\newpage', '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```')
    return head + body, heads, a3


def to_docx(md, out):
    fmt = 'markdown+pipe_tables+yaml_metadata_block+implicit_figures+link_attributes-raw_tex'
    subprocess.run(['pandoc', '-f', fmt, '-o', out, '--standalone'], input=md.encode('utf-8'), check=True)
    style_docx(out)


def style_docx(path):
    import docx
    from docx.enum.section import WD_SECTION
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    d = docx.Document(path)
    for s in d.sections:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.0)
        s.top_margin, s.bottom_margin = Cm(2.0), Cm(1.8)
        s.header_distance = s.footer_distance = Cm(0.9)
        s.different_first_page_header_footer = True
        hp = s.header.paragraphs[0]
        hp.text = ''
        hp.paragraph_format.tab_stops.add_tab_stop(Cm(17.0), WD_TAB_ALIGNMENT.RIGHT)
        r = hp.add_run(f'{HEADER_LEFT}\t{HEADER_RIGHT}')
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
        bdr = OxmlElement('w:pBdr')                       # thin line under the header
        bottom = OxmlElement('w:bottom')
        for k, v in (('w:val', 'single'), ('w:sz', '4'), ('w:space', '1'), ('w:color', '999999')):
            bottom.set(qn(k), v)
        bdr.append(bottom)
        hp._p.get_or_add_pPr().append(bdr)
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.text = ''
        run = fp.add_run()
        for tag, attr in (('w:fldChar', 'begin'), ('w:instrText', None), ('w:fldChar', 'separate')):
            el = OxmlElement(tag)
            if attr:
                el.set(qn('w:fldCharType'), attr)
            else:
                el.set(qn('xml:space'), 'preserve')
                el.text = 'PAGE'
            run._r.append(el)
        run2 = fp.add_run('1')
        end = OxmlElement('w:fldChar')
        end.set(qn('w:fldCharType'), 'end')
        run2._r.append(end)
        for rr in (run, run2):
            rr.font.size = Pt(9)
    byname = {s.name: s for s in d.styles}

    class _S:                                     # pandoc names styles 'Heading 1'; python-docx looks up 'heading 1'
        def __getitem__(self, k):
            return byname[k]
    styles = _S()
    for name in ('Normal', 'Body Text', 'First Paragraph', 'Compact', 'Image Caption', 'Table Caption', 'Table'):
        try:
            st = styles[name]
        except KeyError:
            continue
        st.font.name = 'Calibri'
        st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri') if st.element.rPr is not None and st.element.rPr.rFonts is not None else None
        st.font.size = Pt(10.5)
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(4)
    for name, size in (('Title', 30), ('Subtitle', 16), ('Author', 13), ('Date', 12),
                       ('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11)):
        try:
            st = styles[name]
        except KeyError:
            continue
        st.font.name = 'Calibri'
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        st.paragraph_format.space_before = Pt(10 if name.startswith('Heading') else 6)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True
    styles['Heading 1'].paragraph_format.page_break_before = True
    styles['Title'].paragraph_format.space_before = Pt(200)
    for name in ('Image Caption', 'Table Caption'):
        try:
            st = styles[name]
            st.font.size = Pt(9)
            st.font.italic = True
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            st.paragraph_format.space_after = Pt(8)
        except KeyError:
            pass
    try:
        styles['Source Code'].font.size = Pt(9)
    except KeyError:
        pass
    for par in d.paragraphs:                          # contents list: title, dotted tab, page number
        txt = par.text
        if txt.startswith(('@@TOC1@@', '@@TOC2@@')) and '@@PAGE@@' in txt:
            lvl2 = txt.startswith('@@TOC2@@')
            title, page = txt[8:].split('@@PAGE@@')
            for r in list(par.runs):
                r._r.getparent().remove(r._r)
            pf = par.paragraph_format
            pf.left_indent = Cm(0.7 if lvl2 else 0)
            pf.space_after = Pt(1 if lvl2 else 3)
            pf.space_before = Pt(0 if lvl2 else 4)
            pf.tab_stops.add_tab_stop(Cm(17.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            run = par.add_run(f'{title}\t{page}')
            run.font.size = Pt(10 if lvl2 else 10.5)
            run.font.bold = not lvl2
    in_dict = False
    for t in d.tables:
        pr = t._tbl.tblPr
        w = pr.find(qn('w:tblW'))
        if w is None:
            w = OxmlElement('w:tblW')
            pr.append(w)
        w.set(qn('w:type'), 'pct')
        w.set(qn('w:w'), '5000')
        borders = OxmlElement('w:tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            e = OxmlElement(f'w:{side}')
            for k, v in (('w:val', 'single'), ('w:sz', '4'), ('w:space', '0'), ('w:color', 'A0A0A0')):
                e.set(qn(k), v)
            borders.append(e)
        old = pr.find(qn('w:tblBorders'))
        if old is not None:
            pr.remove(old)
        pr.append(borders)
        hdr = [c.text.strip() for c in t.rows[0].cells] if t.rows else []
        small = hdr == ['Στήλη', 'Τύπος', 'Null', 'Κλειδί', 'Σημασία'] or hdr[:2] == ['Ρόλος', 'Σελίδα']
        widths = None
        if hdr == ['Στήλη', 'Τύπος', 'Null', 'Κλειδί', 'Σημασία']:
            widths = [Cm(3.7), Cm(3.0), Cm(1.0), Cm(2.9), Cm(6.4)]
        elif hdr == ['Ρόλος', 'Σελίδα', 'Αρχείο', 'Διαδικασίες']:
            widths = [Cm(2.1), Cm(3.6), Cm(3.6), Cm(7.7)]
        if widths:
            lay = pr.find(qn('w:tblLayout'))
            if lay is None:
                lay = OxmlElement('w:tblLayout')
                pr.append(lay)
            lay.set(qn('w:type'), 'fixed')
            for gc, wd in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), widths):
                gc.set(qn('w:w'), str(int(wd.twips)))
            for row in t.rows:
                for c, wd in zip(row.cells, widths):
                    c.width = wd
        for ri, row in enumerate(t.rows):
            for c in row.cells:
                if ri == 0:                                 # shaded header row
                    shd = OxmlElement('w:shd')
                    shd.set(qn('w:val'), 'clear')
                    shd.set(qn('w:fill'), 'DCE6F1')
                    c._tc.get_or_add_tcPr().append(shd)
                for par in c.paragraphs:
                    par.paragraph_format.space_after = Pt(0)
                    for run in par.runs:
                        run.font.size = Pt(8 if small else 9)
                        if ri == 0:
                            run.font.bold = True
    # dictionary notes (bullets under each table) in a smaller font
    for par in d.paragraphs:
        if par.style.name == 'Heading 1':
            in_dict = par.text.strip().startswith('8.')
            continue
        if in_dict and par.style.name not in ('Heading 2', 'Heading 3'):
            for run in par.runs:
                run.font.size = Pt(8.5)
    d.save(path)


def page_numbers(docx_path, heads):
    """Lay the document out with LibreOffice and find the page of every heading (after the contents page)."""
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if not soffice or not shutil.which('pdftotext'):
        print('WARNING: soffice/pdftotext missing: the contents list has no page numbers')
        return None
    tmp = tempfile.mkdtemp()
    subprocess.run([soffice, '--headless', '--convert-to', 'pdf', '--outdir', tmp, docx_path],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    pdf = os.path.join(tmp, os.path.splitext(os.path.basename(docx_path))[0] + '.pdf')
    if not os.path.isfile(pdf):
        print('WARNING: LibreOffice did not produce a PDF: no page numbers')
        return None
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout.split('\f')
    found, start = {}, 2
    for _level, title in heads:
        key = re.sub(r'\s+', ' ', title).strip()
        for i in range(start, len(txt)):
            lines = [re.sub(r'\s+', ' ', l).strip() for l in txt[i].split('\n')]
            if key in lines:
                found[title] = i + 1
                start = i
                break
    shutil.rmtree(tmp, ignore_errors=True)
    return found


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, DOCX_NAME)
    md, heads, a3 = build_markdown()
    to_docx(md, out)
    pages = page_numbers(out, heads)
    if pages:
        md, heads, a3 = build_markdown(pages)
        to_docx(md, out)
    with open(os.path.join(BUILD, 'manual.md'), 'w', encoding='utf-8') as fh:
        fh.write(md)
    missing = [t for _l, t in heads if not pages or t not in pages]
    print(f'built {os.path.relpath(out, ROOT)} and {os.path.relpath(a3, ROOT)}'
          + (f'; headings without a page number: {missing}' if missing else ''))
    return out, a3


if __name__ == '__main__':
    main()
