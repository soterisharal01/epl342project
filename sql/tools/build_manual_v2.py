#!/usr/bin/env python3
"""build_manual_v2.py (DOC-7): builds deliverables/MDMS-Cy_User_Manual_v2.docx with make_zip.py's own docx build
(bullet-list and full-width table fixes live there, so 12.zip gets the same manual). Does not touch 12.zip or the
original manual.   python sql/tools/build_manual_v2.py"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_zip as m

f = m.to_docx(m.MANUAL, 'MDMS-Cy User Manual', 'MDMS-Cy_User_Manual_v2.docx')
shutil.copy(f, os.path.join(m.ROOT, 'deliverables', 'MDMS-Cy_User_Manual_v2.docx'))
print('wrote deliverables/MDMS-Cy_User_Manual_v2.docx')
