#!/usr/bin/env python3
"""manual_concise.py (DOC-7): the printed manual must be «συνοπτικό» (spec V.A). This module shortens the manual
Markdown at build time only; docs/20, 21 and 22 stay complete in the repo and in 12.zip.

What it removes (nothing the spec lists is removed: usage, design choices, extras, difficulties, final ER,
data dictionary, limitations and improvements all stay):
  - screenshots not in KEEP_SHOTS (all of them stay in docs/img/manual and in the zip);
  - from doc 22: the relational diagrams (the professor said they are not needed), "The ER in words"
    (it repeats the dictionary), "Coverage check" and "Regenerating";
  - from doc 20: the overview table (each table keeps its own purpose line) and the text of long CHECK
    constraints (the constraint name stays; the full text is in sql/create.sql and docs/20).
Used by make_zip.py (manual in 12.zip) and build_manual_v3.py (deliverables copy)."""
import os
import re

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PRINT_DIR = os.path.join(ROOT, 'build', 'er_print')
PAGE_BREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'
PAGE_W_CM, PAGE_H_CM = 16.0, 20.0          # usable text area of the docx page


def print_er(src_rel):
    """Print copy of an ERDPlus picture: cropped, darkened (thin light-grey lines become dark), rotated to fill a
    portrait page lengthwise. Returns (absolute path, pandoc size attribute). The original file is not changed."""
    from PIL import Image, ImageOps
    src = os.path.join(ROOT, 'docs', src_rel)
    os.makedirs(PRINT_DIR, exist_ok=True)
    out = os.path.join(PRINT_DIR, os.path.basename(src))
    im = Image.open(src).convert('L')
    box = ImageOps.invert(im).getbbox()
    if box:
        im = im.crop(box)
    im = im.point(lambda v: 255 if v > 248 else int(v * 0.35))
    if im.width > im.height:
        im = im.rotate(90, expand=True)
    if im.height > 7000:                     # keep the docx light; still about 300 dpi on the page
        im = im.resize((int(im.width * 7000 / im.height), 7000), Image.LANCZOS)
    im.save(out, optimize=True)
    if im.width / im.height > PAGE_W_CM / PAGE_H_CM:
        return out, f'width={PAGE_W_CM}cm'
    return out, f'height={PAGE_H_CM}cm'

KEEP_SHOTS = {
    # one screenshot for every ★ (must-show) function of docs/tasks.md, plus the login page and the map
    'public-login',
    'public-register-consumer',                                       # ADM-1 consumer self-registration
    'consumer-10_premises',                                           # CON-1 premises + bank accounts
    'consumer-50_readings',                                           # CON-2 readings
    'consumer-30_requests',                                           # CON-4 check / fault requests
    'consumer-40_billing',                                            # CON-5 invoices and payments
    'consumer-80_gdpr', 'operator-gdp_10_review', 'admin-gdp_10_decide',   # GDP-1 the three GDPR stages
    'public-register-technician',                                     # TEC-1 technician registration
    'operator-tec_10_technicians',                                    # TEC-4 approve technicians
    'operator-tec_20_tasks', 'technician-20_tasks',                   # TEC-5 field tasks
    'technician-40_install',                                          # TEC-6 meter install / replace
    'operator-tec_30_meters',                                         # TEC-7 confirm meter -> Active
    'supplier-10_dayahead', 'supplier-20_intraday',                   # MKT-1, MKT-3
    'dso-10_ingest', 'dso-20_vee', 'dso-30_aggregates',               # DSO-1, DSO-2, DSO-4
    'tso-10_tree', 'tso-20_state-refreshed', 'tso-30_aggregates', 'tso-40_shed',   # TSO-1..4
    'tso-50_map',                                                     # extra feature
}
WIDE = {'tso-50_map': '80%'}                # the map needs more room; the others print at SHOT_WIDTH
SHOT_WIDTH = '50%'
DROP_22 = ('Relational diagram', 'The ER in words', 'Coverage check', 'Regenerating')
CHECK_MAX = 60                              # longer CHECK texts print as their name only (full rule in create.sql)


def _section_ranges(lines, level):
    """(title, start, end) of every heading of exactly this level."""
    marks = [(i, l[level + 1:].strip()) for i, l in enumerate(lines)
             if l.startswith('#' * level + ' ') and not l.startswith('#' * (level + 1))]
    out = []
    for k, (i, t) in enumerate(marks):
        end = len(lines)
        for j in range(i + 1, len(lines)):
            m = re.match(r'(#+) ', lines[j])
            if m and len(m.group(1)) <= level:
                end = j
                break
        out.append((t, i, end))
    return out


def shorten_21(text):
    out, seen, skip_caption = [], set(), False
    for line in text.split('\n'):
        if skip_caption:                                    # the italic caption line under a dropped screenshot
            if not line.strip():
                continue
            skip_caption = False
            if re.match(r'\s*\*[^*].*\*\s*$', line):
                continue
        m = re.match(r'\s*!\[([^\]]*)\]\(([^)]+?)([^/)]+)\.png\)\s*$', line)
        if m:
            name = m.group(3)
            if name not in KEEP_SHOTS or name in seen:      # dropped, or already shown once
                skip_caption = True
                continue
            seen.add(name)
            width = WIDE.get(name, SHOT_WIDTH)
            line = f'{line.rstrip()}{{width={width}}}'
        elif re.search(r'!\[[^\]]*\]\([^)]*/er/(relational|erdplus/)[^)]*\)', line):
            continue                                        # relational: not needed (professor); ER: printed in its own pages
        out.append(line)
    text = '\n'.join(out)
    text = re.sub(r', and the \*\*relational diagram\*\*\s+drawn from `create\.sql` \(task DOC-2\)', '', text)
    text = text.replace('The ER in three readable parts, notation and explanation are in',
                        'The ER is printed in three readable parts after section 16 (the whole diagram, '
                        '`docs/img/er/erdplus/er-full.png`, is printed separately on A3); notation and explanation are in')
    return re.sub(r'\n{3,}', '\n\n', text)


def shorten_22(text):
    lines = text.split('\n')
    drop = [(s, e) for t, s, e in _section_ranges(lines, 2) if t.startswith(DROP_22)]
    keep = [l for i, l in enumerate(lines) if not any(s <= i < e for s, e in drop)]
    text = '\n'.join(keep)
    text = re.sub(r'\[(!\[[^\]]*\]\([^)]+\))\]\([^)]+\)', r'\1', text)       # linked images -> plain images
    text = re.sub(r'(?m)^.*relational[^\n]*\.(png|svg)[^\n]*\n', '', text)    # any relational picture left
    text = re.sub(r'(?m)^# 22\. ER and relational diagrams', '# Final ER diagram', text)
    text = re.sub(r'(?m)^.*img/er/erdplus/er-preview\.png.*\n(\s*\n)*(\*[^\n]*\*\s*\n)?', '', text)  # whole diagram: A3 instead
    text = re.sub(r'(?m)^Final ER diagram, whole\s*\n', '', text)
    text = re.sub(r'(?m)^(The same diagram in three parts, easier to read:|Users, geography and billing:|'
                  r'Field work and meters:|Grid, readings and VEE:)\s*$\n?', '', text)   # captions say it; no lone-line pages

    def er_page(m):                                         # each ER picture on its own page, print copy
        path, size = print_er(m.group(2))
        return f'{PAGE_BREAK}\n\n![{m.group(1)}]({path.replace(os.sep, "/")}){{{size}}}'   # break before only: two in a row = blank page
    return re.sub(r'!\[([^\]]*)\]\((img/er/erdplus/[^)]+\.png)\)', er_page, text)


def shorten_20(text):
    lines = text.split('\n')
    ov = [(s, e) for t, s, e in _section_ranges(lines, 2) if t.lower().startswith('overview')]
    lines = [l for i, l in enumerate(lines) if not any(s <= i < e for s, e in ov)]
    out = []
    for l in lines:
        m = re.match(r'- \*\*Check\*\* (`[^`]+`): (.*)$', l)
        if m and len(m.group(2)) > CHECK_MAX:
            l = f'- **Check** {m.group(1)} (full rule in `create.sql`)'
        out.append(l)
    return '\n'.join(out)


def shorten(rel, text):
    rel = rel.replace('\\', '/')
    if rel.endswith('21-user-manual.md'):
        return shorten_21(text)
    if rel.endswith('22-er-diagram.md'):
        return shorten_22(text)
    if rel.endswith('20-data-dictionary.md'):
        return shorten_20(text)
    return text
