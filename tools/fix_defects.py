#!/usr/bin/env python3
"""
修复历史遗留缺陷译文。

分三类处理：
  A. 短句 P0/P1（变量丢失）→ 手工精修译文，补回 {0}/{1} 占位符
  B. 大段 HTML/Jinja/CSS 帮助文档 + 代码字面量 → 清空 msgstr，
     交给带「代码保护」的 translate_sentences.py 重译
  C. 半英半中（词表逐词替换的残次品）→ 清空 msgstr，重新排入句子级翻译队列

清空是安全的：msgid 不动，Frappe 查不到译文时直接回退显示英文原文，不会崩。
"""
import os
import re
import sys
from string import Formatter

import polib

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]

# ---------------------------------------------------------------- A. 手工精修
MANUAL_FIX = {
    '"{0}" is not a valid Google Sheets URL':
        '“{0}”不是有效的 Google 表格网址',
    "'In Global Search' is not allowed for field {0} of type {1}":
        '类型为 {1} 的字段 {0} 不允许使用“在全局搜索中”',
    "'In List View' is not allowed for field {0} of type {1}":
        '类型为 {1} 的字段 {0} 不允许使用“在列表视图中”',
    "'{0}' is not a valid URL":
        '“{0}”不是有效的网址',
    "'{0}' not allowed for type {1} in row {2}":
        '第 {2} 行中，类型 {1} 不允许使用“{0}”',
    '<b>{0}</b> is not a valid URL':
        '<b>{0}</b> 不是有效的网址',
    'Cannot cancel before submitting. See Transition {0}':
        '提交前无法取消。请查看流转 {0}',
    'Cannot change state of Cancelled Document. Transition row {0}':
        '无法更改已取消文档的状态。流转行 {0}',
    'Submitted Document cannot be converted back to draft. Transition row {0}':
        '已提交的文档无法转回草稿。流转行 {0}',
    'Submitted document cannot be converted back to draft while transitioning '
    'from <b>{0} State</b> to <b>{1} State</b>':
        '从 <b>{0} 状态</b>流转到 <b>{1} 状态</b>时，已提交的文档无法转回草稿',
    '{0} {1} is fully billed':
        '{0} {1} 已全额开票',
    'Please select atleast 1 column from {0} to sort/group':
        '请至少从 {0} 中选择 1 列用于排序/分组',
    'Select an item from each set to be used in the Sales Order.':
        '从每个集合中选择一个物料，用于销售订单。',
    'Select a valid Sender Field for creating documents from Email':
        '请选择有效的发件人字段，用于从邮件创建文档',
    'Select a valid Subject field for creating documents from Email':
        '请选择有效的主题字段，用于从邮件创建文档',
    'Please select a field to edit from numpad':
        '请选择要用数字键盘编辑的字段',
    'JavaScript Format: frappe.query_reports[\'REPORTNAME\'] = {}':
        'JavaScript 格式：frappe.query_reports[\'REPORTNAME\'] = {}',
}


def fmt_fields(s):
    """返回 (字段名列表, 错误信息)。解析失败说明 format 语法坏掉。"""
    try:
        return [f for _, f, _, _ in Formatter().parse(s) if f is not None], None
    except Exception as exc:
        return None, str(exc)


def is_longform_code_doc(msgid):
    """大段帮助文档：含 HTML 且带代码块/Jinja/CSS 花括号。"""
    if len(msgid) < 200:
        return False
    has_html = bool(re.search(r"<(h[1-6]|div|ol|ul|pre|code|table)\b", msgid, re.I))
    has_code = bool(re.search(r"<pre>|<code>|\{\{|\{%|\{\s*[a-z-]+\s*:", msgid))
    return has_html and has_code


def is_code_literal(msgid):
    """代码字面量：JSON / 对象字面量 / gettext 调用。"""
    return bool(
        re.search(r"[\[\{]\s*[\"']\w+[\"']\s*:", msgid)
        or re.search(r"\b_\(\s*[\"']", msgid)
    )


def is_half_translated(msgstr):
    """半英半中：译文含中文，却仍残留 4 个以上连续英文单词，且英文占比高。"""
    if not re.search(r"[\u4e00-\u9fff]", msgstr):
        return False
    if not re.search(r"\b([A-Za-z]+\s+){3,}[A-Za-z]+\b", msgstr):
        return False
    stripped = re.sub(r"\{[^}]*\}|<[^>]+>|&\w+;", "", msgstr)
    en = len(re.findall(r"[A-Za-z]", stripped))
    zh = len(re.findall(r"[\u4e00-\u9fff]", stripped))
    if en + zh == 0:
        return False
    return en / (en + zh * 2) > 0.35


def main():
    stats = {"manual": 0, "clear_code": 0, "clear_half": 0, "clear_broken": 0}
    detail = []

    for path in PO_FILES:
        po = polib.pofile(path)
        changed = False
        base = os.path.basename(path)

        for entry in po:
            mid, mstr = entry.msgid, entry.msgstr
            if not mid.strip():
                continue

            # A. 手工精修（即使 msgstr 已被清空也要补上）
            if mid in MANUAL_FIX:
                if entry.msgstr != MANUAL_FIX[mid]:
                    entry.msgstr = MANUAL_FIX[mid]
                    stats["manual"] += 1
                    detail.append(("手工精修", base, mid[:60]))
                    changed = True
                continue

            if not mstr.strip():
                continue

            src_f, _ = fmt_fields(mid)
            tgt_f, tgt_err = fmt_fields(mstr)

            broken = bool(tgt_err)
            if not broken and tgt_f is not None and src_f is not None:
                broken = bool(set(tgt_f) - set(src_f)) or bool(set(src_f) - set(tgt_f))

            # B. 大段代码文档 / 代码字面量 → 清空重译
            if is_longform_code_doc(mid) or is_code_literal(mid):
                if broken or is_half_translated(mstr):
                    entry.msgstr = ""
                    stats["clear_code"] += 1
                    detail.append(("清空·代码文档", base, mid[:60]))
                    changed = True
                    continue

            # C. 半英半中残次品 → 清空重译
            if is_half_translated(mstr):
                entry.msgstr = ""
                stats["clear_half"] += 1
                changed = True
                continue

            # D. 其余 format 坏掉但无手工译文的 → 清空（绝不留崩溃隐患）
            if broken:
                entry.msgstr = ""
                stats["clear_broken"] += 1
                detail.append(("清空·格式损坏", base, mid[:60]))
                changed = True

        if changed:
            po.save(path)
            print(f"已写回 {base}")

    print("\n===== 修复统计 =====")
    print(f"  A 手工精修补回占位符 : {stats['manual']}")
    print(f"  B 清空·代码帮助文档  : {stats['clear_code']}")
    print(f"  C 清空·半英半中残次品: {stats['clear_half']}")
    print(f"  D 清空·格式损坏      : {stats['clear_broken']}")
    print(f"  合计处理             : {sum(stats.values())}")

    print("\n----- 明细（半英半中除外，量大已折叠）-----")
    for kind, base, txt in detail:
        print(f"  [{kind}] ({base}) {txt}".replace("\n", "\\n"))


if __name__ == "__main__":
    sys.exit(main())
