#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一次性脚本：把「已翻译」条目里所有 BOM 相关写法统一为「物料清单」。
- 仅作用于 msgstr（译文），绝不改 msgid（程序查找键）。
- 用户 2026-08-06 拍板：BOM(Bill of Materials) 作为业务缩写例外，翻成「物料清单」。
- 配合 classify_v3.normalize_bom 与 translate_sentences 的 post-step，
  使历史已译 + 未来机翻的 BOM 全部一致。
用法：python normalize_existing_bom.py
"""
import os
import polib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from classify_v3 import normalize_bom

PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]


def main():
    total_changed = 0
    for po_path in PO_FILES:
        if not os.path.exists(po_path):
            continue
        po = polib.pofile(po_path)
        changed = 0
        for e in po:
            if e.msgid_plural or not e.msgid or not e.msgid.strip():
                continue
            if "BOM" not in e.msgid:
                continue
            if not e.msgstr or not e.msgstr.strip():
                continue  # 空条目留给续跑机翻（已改分类器，会翻成物料清单）
            new = normalize_bom(e.msgstr)
            if new != e.msgstr.strip():
                e.msgstr = new
                changed += 1
        if changed:
            po.save(po_path)
            print(f"{os.path.basename(po_path)}: 归一化 {changed} 条 BOM 译文 -> 物料清单")
        else:
            print(f"{os.path.basename(po_path)}: 无 BOM 译文需归一化")
        total_changed += changed
    print(f"合计归一化 {total_changed} 条")


if __name__ == "__main__":
    main()
