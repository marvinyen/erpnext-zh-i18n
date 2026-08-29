#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出「机器不自动翻译」的全部空条目清单（T_* 保持英文 + M_* 需人工）。
输出 CSV：translations_manual_review.csv
列：app, msgid, category, category_label, decision, reason
"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polib
from classify_v3 import classify, CATEGORY_LABEL, PO_FILES, HERE

OUT = os.path.join(HERE, "translations_manual_review.csv")
rows = []
for p in PO_FILES:
    if not os.path.exists(p):
        continue
    app = os.path.basename(p).replace("_zh.po", "")
    for e in polib.pofile(p):
        if e.msgid_plural or not e.msgid or not e.msgid.strip():
            continue
        if e.msgstr and e.msgstr.strip():
            continue  # 已翻译的不在清单内
        cat, do_tr, why = classify(e.msgid)
        if cat.startswith("U_"):
            continue  # 机器会翻的不列
        decision = "需人工决定" if cat.startswith("M_") else "保持英文(设计)"
        rows.append((app, e.msgid.strip(), cat, CATEGORY_LABEL.get(cat, cat), decision, why))

# 排序：需人工在前，其余按类别
rows.sort(key=lambda r: (0 if r[4] == "需人工决定" else 1, r[2]))
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["app", "msgid", "category", "category_label", "decision", "reason"])
    w.writerows(rows)

n_manual = sum(1 for r in rows if r[4] == "需人工决定")
n_keep = len(rows) - n_manual
print(f"已写出: {OUT}")
print(f"  机器不自动翻的空条目合计 = {len(rows)}")
print(f"    需人工决定 (M_*) = {n_manual}")
print(f"    保持英文   (T_*) = {n_keep}")
