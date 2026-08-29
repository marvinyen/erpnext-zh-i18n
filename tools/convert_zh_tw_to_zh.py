#!/usr/bin/env python3
"""Convert ERPNext Traditional Chinese (zh_TW) .po files to Simplified Chinese (zh),
then normalize Taiwanese Simplified terms to mainland-China conventions.

Steps:
  1. OpenCC 'tw2s'  -> Traditional Chinese to Simplified Chinese (glyph + common terms)
  2. CN normalization mapping -> fix Taiwanese-specific terms to mainland conventions
  3. Fill a few empty core terms (Company/Search/Cancel/Role)
Only msgstr values are touched; msgid (English source) and comments stay intact.
"""
import polib
from opencc import OpenCC

BASE = "/Users/marvinyen/Documents/2026/00Marvin/2026/workbuddy/2026-08-05-13-10-13/erpnext/translations"
cc = OpenCC("tw2s")

# Order matters: longer / composite phrases first to avoid chain-replacement.
CN_NORMALIZE = [
    ("材料清单", "物料清单"),   # BOM: Bill of Materials
    ("清单", "列表"),           # List
    ("文件", "文档"),           # Document
    ("档案", "文件"),           # File
    ("设定", "设置"),           # Settings
    ("列印", "打印"),           # Print
    ("预设", "默认"),           # Default
    ("使用者", "用户"),         # User
    ("模组", "模块"),           # Module
    ("讯息", "消息"),           # Message
    ("新增", "新建"),           # Add / New
    ("帐号", "账号"),           # Account
    ("储存", "保存"),           # Save
    ("品项", "物料"),           # Item
    ("专案", "项目"),           # Project
    ("登入", "登录"),           # Login
    ("选单", "菜单"),           # Menu
    ("搜寻", "搜索"),           # Search
    ("呈交", "提交"),           # Submit
    ("软体", "软件"),           # Software
    ("视窗", "窗口"),           # Window
    ("连线", "连接"),           # Connection
    ("导览", "导航"),           # Navigation
    ("币别", "币种"),           # Currency
    ("汇出", "导出"),           # Export
    ("汇入", "导入"),           # Import
]

# Core UI terms: force standard mainland-China translation by msgid,
# overriding any Taiwanese residual (Item/List/Submit etc. were wrong in zh_TW).
EXTRA_TERMS = {
    "Company": "公司",
    "Search": "搜索",
    "Cancel": "取消",
    "Role": "角色",
    "Item": "物料",
    "List": "列表",
    "Submit": "提交",
    "File": "文件",
    "Software": "软件",
    "Account": "账号",
}


def convert_po(src: str, dst: str) -> None:
    po = polib.pofile(src)
    n_tw2s = 0
    n_norm = 0

    for entry in po:
        targets = []
        if entry.msgstr:
            targets.append(("msgstr", entry.msgstr))
        if entry.msgstr_plural:
            for k in list(entry.msgstr_plural.keys()):
                if entry.msgstr_plural[k]:
                    targets.append((f"plural:{k}", entry.msgstr_plural[k]))

        for attr, val in targets:
            s = cc.convert(val)            # step 1: Traditional -> Simplified
            n_tw2s += 1
            for tai, cn in CN_NORMALIZE:   # step 2: TW term -> CN term
                if tai in s:
                    s = s.replace(tai, cn)
                    n_norm += 1
            if attr == "msgstr":
                entry.msgstr = s
            else:
                _, k = attr.split(":")
                entry.msgstr_plural[k] = s

    # step 3: force standard mainland translation for core UI terms
    # (override ANY Taiwanese residual, not only empty ones)
    n_fill = 0
    for entry in po:
        if entry.msgid in EXTRA_TERMS:
            entry.msgstr = EXTRA_TERMS[entry.msgid]
            n_fill += 1

    po.metadata["Language"] = "zh"
    po.metadata["Language-Team"] = "Chinese (Simplified, mainland)"
    po.save(dst)
    print(f"{src}\n  -> tw2s converted: {n_tw2s}, CN-normalized: {n_norm}, core filled: {n_fill}")


if __name__ == "__main__":
    convert_po(f"{BASE}/frappe_zh_TW.po", f"{BASE}/frappe_zh.po")
    convert_po(f"{BASE}/erpnext_zh_TW.po", f"{BASE}/erpnext_zh.po")
    print("Done.")
