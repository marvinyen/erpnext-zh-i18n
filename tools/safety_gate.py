#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""入库前安全闸门：检测译文是否会让 ERPNext 程序出错（只读，不修改任何文件）

判定原理
--------
Frappe 的 frappe._(msg) 只做「查表返回字符串」，本身不会崩。
真正的风险在调用方：  frappe._("... {0} ...").format(value)
所以危险与否，取决于「译文能不能安全地被 .format() 处理」。
本脚本直接用 Python 自带的 string.Formatter 解析译文——这是最权威的判定，
比正则可靠（正则会漏掉 "{0} {1}}" 这种多一个右括号的情况）。

危险分级
--------
  P0-a  译文 format 语法坏掉      -> .format() 抛 ValueError，页面 500  【必须修】
  P0-b  译文多出原文没有的字段名  -> .format() 抛 KeyError，页面 500    【必须修】
  P1    译文丢失原文的 {0}/%s     -> 不崩溃，但变量值显示不出来          【建议修】
  P2    HTML 标签数量不一致       -> 不崩溃，可能排版错乱                【可接受】
  P3    保护令牌 XX0XX 残留       -> 界面出现乱码字符                    【必须修】

退出码：0 = 可安全入库；1 = 存在 P0/P3，禁止入库
"""
import os
import re
import sys
import polib
from string import Formatter

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]

FMT = Formatter()
PH_PCT = re.compile(r"%\([^)]*\)[sd]|%\d*\$?[sd]")   # %s / %(name)s
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
SENT = re.compile(r"XX\d+XX")                        # 变量保护令牌


def parse_fields(s):
    """返回 (是否可安全 format, 字段名集合, 错误信息)"""
    try:
        return True, {f for _, f, _, _ in FMT.parse(s) if f is not None}, ""
    except Exception as e:
        return False, set(), f"{type(e).__name__}: {e}"


def scan(po_files=None):
    issues = {"P0a": [], "P0b": [], "P1": [], "P2": [], "P3": []}
    total = 0
    for p in (po_files or PO_FILES):
        if not os.path.exists(p):
            continue
        app = os.path.basename(p)
        for e in polib.pofile(p):
            if e.msgid_plural or not e.msgstr or not e.msgstr.strip():
                continue
            total += 1
            s, t = e.msgid, e.msgstr

            ok_s, fs, _ = parse_fields(s)
            ok_t, ft, err = parse_fields(t)

            # P0-a：原文本来能 format，译文却语法坏了
            if ok_s and not ok_t:
                issues["P0a"].append((app, s, t, err))
                continue

            if ok_s and ok_t:
                extra = ft - fs
                if extra:                       # P0-b：凭空多出字段名
                    issues["P0b"].append((app, s, t, f"多出 {sorted(extra)[:2]}"))
                lost = fs - ft
                if lost:                        # P1：丢了变量
                    issues["P1"].append((app, s, t, f"丢失 {sorted(lost)[:3]}"))

            # P1（%s 系列）
            lost_pct = set(PH_PCT.findall(s)) - set(PH_PCT.findall(t))
            if lost_pct:
                issues["P1"].append((app, s, t, f"丢失 {sorted(lost_pct)[:3]}"))

            # P2：标签数不一致
            if len(TAG.findall(s)) != len(TAG.findall(t)):
                issues["P2"].append((app, s, t, f"{len(TAG.findall(s))}->{len(TAG.findall(t))}"))

            # P3：哨兵残留
            if SENT.search(t):
                issues["P3"].append((app, s, t, "XX_XX 未还原"))

    return total, issues


LABEL = {
    "P0a": "崩溃·译文format语法坏掉 (ValueError)",
    "P0b": "崩溃·译文多出字段名   (KeyError)",
    "P1": "信息丢失·变量显示不出来",
    "P2": "排版·HTML标签数不一致",
    "P3": "乱码·保护令牌未还原",
}


def main():
    total, iss = scan()
    blocking = len(iss["P0a"]) + len(iss["P0b"]) + len(iss["P3"])

    print(f"===== 翻译安全闸门：已译条目 {total} 条 =====")
    for k in ("P0a", "P0b", "P1", "P2", "P3"):
        mark = "  [必须修]" if k in ("P0a", "P0b", "P3") and iss[k] else ""
        print(f"  {k:4s} {LABEL[k]:34s} = {len(iss[k]):4d}{mark}")
    print()

    for k in ("P0a", "P0b", "P3", "P1", "P2"):
        if not iss[k]:
            continue
        print(f"---- {k} {LABEL[k]} ----")
        for app, s, t, why in iss[k][:15]:
            print(f"  [{app}] {why}")
            print(f"      原: {s[:64]!r}")
            print(f"      译: {t[:64]!r}")
        if len(iss[k]) > 15:
            print(f"  ...另有 {len(iss[k]) - 15} 条")
        print()

    if blocking:
        print(f"结论：存在 {blocking} 条会导致页面 500 的条目，禁止入库，必须先修。")
    else:
        print("结论：无崩溃风险，可安全入库。")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
