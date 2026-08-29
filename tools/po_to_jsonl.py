#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导出 .po 译文为 JSONL，供安装脚本导入数据库 tabTranslation（语言包安装用）。

输出: translations_data.jsonl
  每行: ["英文源文本", "中文译文", "Frappe 语言代码"]
  Frappe 语言代码: zh (简体中文) / zh-TW (繁體中文)

用法:
  python3 po_to_jsonl.py
"""
import polib
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))

# 源文件 -> Frappe 语言代码（注意：Frappe 繁体代码用连字符 zh-TW）
MAP = {
    "frappe_zh.po": "zh",
    "erpnext_zh.po": "zh",
    "frappe_zh_TW.po": "zh-TW",
    "erpnext_zh_TW.po": "zh-TW",
}

OUT = os.path.join(BASE, "translations_data.jsonl")


def main():
    n = 0
    with open(OUT, "w", encoding="utf-8") as f:
        for fn, lang in MAP.items():
            p = os.path.join(BASE, fn)
            if not os.path.exists(p):
                print(f"[跳过] 不存在: {fn}")
                continue
            for e in polib.pofile(p):
                if e.msgid_plural or not e.msgid or not e.msgid.strip():
                    continue
                m = (e.msgstr or "").strip()
                if not m:
                    continue
                f.write(json.dumps([e.msgid, m, lang], ensure_ascii=False) + "\n")
                n += 1
    print(f"导出 {n} 条译文 -> {OUT}")


if __name__ == "__main__":
    main()
