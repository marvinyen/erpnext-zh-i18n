#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
由简体中文 (zh) .po 生成 / 补全 繁体中文 (zh_TW) .po。

方法：
  1. OpenCC 's2twp'  -> 简体转繁体（字形 + 台湾常用语，如 软件->軟體、模块->模組）
  2. ERPNext 领域术语微调 -> 仅对 OpenCC 不转换或不到位者强制套用台湾用语
     （物料清单->材料清單、提交->呈交）

策略（尊重既有工作）：
  - 仅填补 zh_TW 中【空白】的条目；
  - 已存在繁体译文的条目【保留不动】（可能来自人工或更早的高质量翻译）。

只读 zh 源、只写 zh_TW 文件，不改动任何简体文件。
"""
import polib
from opencc import OpenCC

BASE = "/Users/marvinyen/Documents/2026/00Marvin/2026/workbuddy/2026-08-05-13-10-13/erpnext/translations"
cc = OpenCC("s2twp")

# ERPNext 领域术语：OpenCC 不转换或转换不到位时，强制套用台湾用语。
# 顺序：更长 / 更具体的在前，避免被短词先切走。
EXTRA_TW = [
    ("物料清单", "材料清單"),   # BOM: Bill of Materials
    ("提交", "呈交"),           # Submit（台湾常用 呈交 / 送出）
]


def gen(src_zh: str, src_tw: str) -> int:
    po_zh = polib.pofile(src_zh)
    po_tw = polib.pofile(src_tw)

    # 建 zh_TW 现有译文索引（msgid -> entry）
    tw_entries = {}
    for e in po_tw:
        if e.msgid:
            tw_entries[e.msgid] = e

    n_fill = 0
    for e in po_zh:
        if e.msgid_plural or not e.msgid or not e.msgid.strip():
            continue
        zh = (e.msgstr or "").strip()
        if not zh:
            continue
        te = tw_entries.get(e.msgid)
        if te is not None and te.msgstr and te.msgstr.strip():
            continue  # 已有繁体译文，保留
        tw = cc.convert(zh)
        for cn, twt in EXTRA_TW:
            if cn in tw:
                tw = tw.replace(cn, twt)
        if te is None:
            # zh_TW 里没有对应条目（理论上不该发生，防御性新建）
            ne = polib.POEntry()
            ne.msgid = e.msgid
            ne.msgstr = tw
            po_tw.append(ne)
            tw_entries[e.msgid] = ne
        else:
            te.msgstr = tw
        n_fill += 1

    po_tw.metadata["Language"] = "zh_TW"
    po_tw.metadata["Language-Team"] = "Chinese (Traditional, Taiwan)"
    po_tw.save(src_tw)
    print(f"{src_tw}\n  新补繁体: {n_fill} 条")
    return n_fill


if __name__ == "__main__":
    gen(f"{BASE}/frappe_zh.po", f"{BASE}/frappe_zh_TW.po")
    gen(f"{BASE}/erpnext_zh.po", f"{BASE}/erpnext_zh_TW.po")
    print("Done.")
