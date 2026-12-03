#!/usr/bin/env python3
"""build_manual_v3.py (DOC-7): the concise printed manual (manual_concise.py) as deliverables/MDMS-Cy_User_Manual_v3.docx.
Same build as the manual inside 12.zip. Does not touch v1, v2 or 12.zip.   python sql/tools/build_manual_v3.py"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_zip as m
import manual_concise

f = m.to_docx(m.MANUAL, 'MDMS-Cy User Manual', 'MDMS-Cy_User_Manual_v3.docx', manual_concise.shorten)
shutil.copy(f, os.path.join(m.ROOT, 'deliverables', 'MDMS-Cy_User_Manual_v3.docx'))
print('wrote deliverables/MDMS-Cy_User_Manual_v3.docx')
