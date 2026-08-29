#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""精确统计 .po 翻译进度（polib 解析，避免 grep 折行误判）"""
import os, re, sys
import polib

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]

PLACEHOLDER = re.compile(r"(\{[^{}]*\}|%\([^)]*\)[sd]|%[sd])")

def classify(src):
    s = src.strip()
    if not s:
        return "empty"
    stripped = PLACEHOLDER.sub("", s).strip()
    if not stripped or not re.search(r"[A-Za-z]", stripped):
        return "fmt_only"
    if PLACEHOLDER.search(s):
        return "has_placeholder"
    if re.fullmatch(r"[A-Za-z]{1,3}\d{0,4}", s) or re.fullmatch(r"[A-Z]\d+", s):
        return "single_word"
    return "sentence"

total_empty = 0
total_mt = 0
total_manual = 0
total_keep = 0
for p in PO_FILES:
    if not os.path.exists(p):
        continue
    po = polib.pofile(p)
    empty = mt = manual = filled = keep = 0
    for e in po:
        if e.msgid_plural or not e.msgid or not e.msgid.strip():
            continue
        if e.msgstr and e.msgstr.strip():
            filled += 1
            continue
        empty += 1
        c = classify(e.msgid)
        if c in ("fmt_only", "single_word"):
            keep += 1          # 纯格式串 / 超短缩写：保持英文，非人工
        elif c == "has_placeholder":
            mt += 1
        else:
            mt += 1
    total_empty += empty; total_mt += mt; total_manual += manual; total_keep += keep
    print(f"{os.path.basename(p):16s} 总={len(po):5d} 已译={filled:5d} 空={empty:5d} (可机翻={mt:5d} 保持英文={keep:4d} 需人工={manual:4d})")
print(f"{'合计':14s}   空={total_empty} 可机翻={total_mt} 保持英文={total_keep} 需人工={total_manual}")
