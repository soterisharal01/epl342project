#!/usr/bin/env python3
"""build_manual_v2.py (DOC-7): builds deliverables/MDMS-Cy_User_Manual_v2.docx with the same pandoc call as make_zip.py,
after putting a blank line before bullet lists that follow a paragraph line (pandoc glued them into one run-on paragraph).
Does not touch 12.zip or the original manual.   python sql/tools/build_manual_v2.py"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_zip as m

orig = m.prepare_markdown
BULLET = re.compile(r'- ')
LISTLINE = re.compile(r'\s*- |\s{2,}\S')


def fixed(parts, title):
    md, used = orig(parts, title)
    out = []
    for line in md.split('\n'):
        if BULLET.match(line) and out and out[-1].strip() and not LISTLINE.match(out[-1]) \
                and not out[-1].startswith(('|', '>')):
            out.append('')
        out.append(line)
    return '\n'.join(out), used


m.prepare_markdown = fixed
f = m.to_docx(m.MANUAL, 'MDMS-Cy User Manual', 'MDMS-Cy_User_Manual_v2.docx')
shutil.copy(f, os.path.join(m.ROOT, 'deliverables', 'MDMS-Cy_User_Manual_v2.docx'))
print('wrote deliverables/MDMS-Cy_User_Manual_v2.docx')
