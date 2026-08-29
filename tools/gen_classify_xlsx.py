#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全量分类审计 + 生成 Excel 供用户逐类核对"""
import os, re, collections
import polib
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from classify_v3 import classify, CATEGORY_LABEL, PO_FILES, HERE

rows = []
for p in PO_FILES:
    if not os.path.exists(p):
        continue
    app = os.path.basename(p).replace("_zh.po", "")
    for e in polib.pofile(p):
        if e.msgid_plural or not e.msgid or not e.msgid.strip():
            continue
        if e.msgstr and e.msgstr.strip():
            continue
        cat, do_tr, why = classify(e.msgid)
        rows.append((app, e.msgid.strip(), cat, do_tr, why))

total = len(rows)
cnt = collections.Counter(r[2] for r in rows)
n_tr = sum(1 for r in rows if r[3])
n_no = total - n_tr

print(f"===== 全量分类审计 v3：空条目 {total} 条 =====")
print(f"要翻译 = {n_tr}   不翻译 = {n_no}   校验: {n_tr}+{n_no}={n_tr+n_no} "
      f"{'OK 一致' if n_tr+n_no==total else 'ERROR 不一致'}\n")

groups = collections.defaultdict(int)
for c, n in cnt.items():
    groups[CATEGORY_LABEL.get(c, c)[:1]] += n
for g in sorted(groups):
    print(f"  组{g}: {groups[g]} 条")
print()
for c, n in cnt.most_common():
    print(f"  {CATEGORY_LABEL.get(c,c):32s} {n:5d}")

# ---------- Excel ----------
wb = Workbook()
H_FILL = PatternFill("solid", fgColor="1F4E79")
H_FONT = Font(color="FFFFFF", bold=True, name="微软雅黑", size=11)
YES = PatternFill("solid", fgColor="E2EFDA")
NO  = PatternFill("solid", fgColor="FCE4D6")

def style_header(ws, headers, widths):
    ws.append(headers)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.fill = H_FILL; c.font = H_FONT
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "A2"

# Sheet 1 总览
ws = wb.active; ws.title = "分类总览"
style_header(ws, ["分类", "条数", "是否翻译", "判定依据"], [34, 10, 12, 58])
sample_reason = {}
for _, _, c, d, why in rows:
    sample_reason.setdefault(c, (d, why))
for c, n in cnt.most_common():
    d, why = sample_reason[c]
    ws.append([CATEGORY_LABEL.get(c, c), n, "翻译" if d else "保持英文", why])
    ws.cell(ws.max_row, 3).fill = YES if d else NO
ws.append([])
ws.append(["合计", total, f"翻译 {n_tr} / 保持英文 {n_no}", ""])
for c in ws[ws.max_row]:
    c.font = Font(bold=True, name="微软雅黑")

# Sheet 2 不翻译明细
ws2 = wb.create_sheet("① 保持英文（程序技术类）")
style_header(ws2, ["来源", "英文原文", "分类", "为什么不翻"], [10, 88, 30, 44])
for app, src, c, d, why in rows:
    if not d:
        ws2.append([app, src[:400], CATEGORY_LABEL.get(c, c), why])

# Sheet 3 要翻译明细
ws3 = wb.create_sheet("② 需要翻译（使用者可见）")
style_header(ws3, ["来源", "英文原文", "分类", "说明"], [10, 96, 30, 40])
for app, src, c, d, why in rows:
    if d:
        ws3.append([app, src[:400], CATEGORY_LABEL.get(c, c), why])

# Sheet 4 已翻样本
import json
cache_p = os.path.join(HERE, ".translate_cache.json")
if os.path.exists(cache_p):
    ws4 = wb.create_sheet("③ 已翻译样本（质量核对）")
    style_header(ws4, ["英文原文", "机器译文"], [80, 60])
    for k, v in json.load(open(cache_p, encoding="utf-8")).items():
        ws4.append([k[:400], v[:400]])

out = os.path.join(HERE, "翻译分类审计清单.xlsx")
wb.save(out)
print(f"\nExcel 已生成: {out}")
