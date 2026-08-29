#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分类器 v3 —— 严格区分「程序/技术字符串(不翻)」与「使用者可见文案(要翻)」

设计原则（用户明确要求）：
  程序语言/技术标识 -> 一律不翻，避免影响软件运行
  使用者会看到的文案 -> 才翻译

v3 相对 v2 修补的漏洞（由逆向审计发现）：
  1. Frappe 内部字段名 lft/rgt/idx/parenttype 等 -> 之前误判为要翻的单词
  2. 纸张尺寸只认 A/B 系列，漏了 C5E/DL/Letter/Legal 等
  3. 代码块（<pre>/<code>/含 frappe.xxx API）-> 明确归为不翻
  4. Cron/正则/MIME/HTTP 动词等技术术语
  5. 颜色名(blue/red/cyan) -> 界面可见，确认为要翻
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]

PH = re.compile(r"(\{[^{}]*\}|%\([^)]*\)[sd]|%[sd])")
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
URL = re.compile(r"https?://\S+")

# ============ 纯技术标识（绝不翻）============
RE_SNAKE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(_[A-Za-z0-9]+)+$")  # item_code / Period_from_date
RE_CAMEL = re.compile(r"^[a-z]+([A-Z][a-z0-9]*)+$")               # docType
RE_DOTTED = re.compile(r"^[a-zA-Z_]+(\.[a-zA-Z_]+)+$")            # frappe.utils.now
RE_FILE = re.compile(r"^\S+\.(py|js|json|html|css|md|csv|png|svg|txt|xml|cfg|ini|yaml|yml)$", re.I)
RE_HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
RE_VER = re.compile(r"^v?\d+(\.\d+)+$")
RE_TZ = re.compile(r"^(Africa|America|Antarctica|Arctic|Asia|Atlantic|Australia|Europe|Indian|"
                   r"Pacific|Etc|US|Canada|Brazil|Chile|Mexico)/")
RE_BLOOD = re.compile(r"^(A|B|AB|O)[+\-]$")

# 纸张/信封尺寸（含 v2 漏掉的 C 系列与常见信封规格）
RE_PAPER = re.compile(r"^([ABC]\d{1,2}[A-Z]?|DL|Letter|Legal|Tabloid|Ledger|Executive|Folio|Statement)$")

# Frappe/ERPNext 框架内部字段名与保留字（界面不显示，翻了会出问题）
FRAMEWORK_IDS = {
    "lft", "rgt", "idx", "docstatus", "parenttype", "parentfield", "owner", "modified",
    "modified_by", "creation", "naming_series", "amended_from", "doctype", "docname",
    "fieldname", "fieldtype", "options", "parent", "name", "cint", "flt", "cstr",
    "nowdate", "getdate", "throw", "msgprint", "bench", "frappe", "erpnext",
}

# 编程 / 协议 / 技术缩写
TECH_ABBR = {
    "CSS", "JS", "HTML", "JSON", "XML", "SQL", "API", "URL", "URI", "UUID", "CSV", "PDF",
    "PNG", "SVG", "HTTP", "HTTPS", "CMD", "DESC", "ASC", "UTC", "GMT", "ID", "PK", "FK",
    "BFS", "DFS", "RAM", "CPU", "SMTP", "IMAP", "POP", "SSL", "TLS", "DNS", "IP", "CLI",
    "SDK", "YAML", "JWT", "REST", "GET", "POST", "PUT", "PATCH", "MB", "KB", "GB", "PX",
    "EM", "REM", "OAUTH", "LDAP", "SAML", "MIME", "ASCII", "UTF", "BASE64", "MD5", "SHA",
    "REGEX", "CRON", "STDOUT", "STDERR", "ENV", "TMP", "DIR",
}

# 业务缩写（用户 2026-08-06 决定：全部保持英文）
# 理由：FIFO / IBAN / CRM 这类在中文 ERP 圈本来就直接用英文，
#       翻成「先进先出」「国际银行账号」反而不好找、下拉选项也会变长。
# ★ 例外：BOM（Bill of Materials）用户要求翻成「物料清单」（中文 ERP 标准术语），
#   故从本集合移除，交由翻译流程处理，并在 translate_sentences.py 用 normalize_bom 强制统一。
BIZ_ABBR = {
    # 库存与成本
    "FIFO", "LIFO", "FEFO", "SKU", "UOM", "MRP", "MPS", "WIP", "COGS",
    # 编码与标识
    "IBAN", "ISBN", "ISSN", "EAN", "GTIN", "UPC", "PZN", "PID", "PCV", "HSN",
    "SAC", "GSTIN", "VAT", "TIN", "SSN", "PAN", "BIC", "SWIFT",
    # 单据与流程
    "RFQ", "PO", "SO", "GRN", "RMA", "ETA", "ETD", "LPO", "DN", "CN",
    # 业务系统与渠道
    "CRM", "ERP", "POS", "HR", "KPI", "SLA", "B2B", "B2C", "SMS", "BCC", "CC",
    "OTP", "QR", "EMI", "TDS", "TCS",
}
TECH_ABBR |= BIZ_ABBR

# BOM 例外归一化：用户要求 BOM（Bill of Materials）统一翻成「物料清单」。
# 机翻可能给出 "BOM" / "物料列表" / "材料明细表" 等不一致写法，这里强制统一。
# 仅作用于 msgstr（译文），绝不碰 msgid（查找键）。
# 必须用 re.ASCII：Python3 默认 \b 是 Unicode 感知的，中文算 word char，
# 导致 "BOM项目" 中 M 与 项 之间无边界、\bBOM\b 匹配不到。加 re.ASCII 后边界只看 ASCII。
_BOM_WORD = re.compile(r"\bBOM\b", re.ASCII)  # 严格大写 BOM，避免误伤 BOMB 之类
_BOM_VARIANTS = ("物料列表", "材料明细表", "材料列表")


def normalize_bom(s):
    """把译文里所有 BOM 相关写法统一为「物料清单」。msgid 不受影响。"""
    if not s:
        return s
    s = _BOM_WORD.sub("物料清单", s)
    for v in _BOM_VARIANTS:
        s = s.replace(v, "物料清单")
    return s


# 技术术语单词（小写/首字母大写形式也算）
TECH_WORDS = {"cron", "regex", "webhook", "socketio", "redis", "nginx", "gunicorn",
              "supervisor", "traceback", "changelog", "boolean", "varchar", "int",
              "float", "datetime", "timestamp", "blob", "longtext", "smallint"}

# 代码块特征：出现这些几乎可以断定是给开发者看的代码示例
RE_CODEBLOCK = re.compile(r"(<pre|<code|frappe\.(db|utils|session|get_doc|form_dict)|"
                          r"doc\.[a-z_]+\s*==|parent\.[a-z_]+|querySelector|root_element)")


def classify(s):
    """返回 (类别码, 是否翻译, 说明)"""
    t = s.strip()
    if not t:
        return "X_empty", False, "空字符串"

    core = URL.sub("", TAG.sub("", PH.sub("", t))).strip()
    if not re.search(r"[A-Za-z]", core):
        return "T_fmt_symbol", False, "纯格式串/符号/仅占位符，无可译文字"

    # —— 代码示例块（开发者用）——
    if RE_CODEBLOCK.search(t):
        return "T_code_block", False, "含代码/框架 API 调用，属开发者示例"

    # —— 纯技术标识 ——
    if RE_TZ.match(t):
        return "T_timezone", False, "时区标识符，系统内部值"
    if RE_FILE.fullmatch(t):
        return "T_filename", False, "文件名，程序路径"
    if RE_HEX.fullmatch(t):
        return "T_color_code", False, "十六进制颜色码"
    if RE_VER.fullmatch(t):
        return "T_version", False, "版本号"
    if RE_SNAKE.fullmatch(t):
        return "T_snake_id", False, "snake_case 字段名/钩子名"
    if RE_DOTTED.fullmatch(t):
        return "T_dotted_id", False, "点分标识符（模块路径/域名）"
    if RE_CAMEL.fullmatch(t):
        return "T_camel_id", False, "camelCase 变量名"
    if t.lower() in FRAMEWORK_IDS:
        return "T_framework_id", False, "Frappe 框架内部字段/保留字"
    if t.lower() in TECH_WORDS:
        return "T_tech_word", False, "技术术语，业界通用不译"
    if RE_PAPER.fullmatch(t):
        return "T_paper_size", False, "纸张/信封尺寸规格"
    if RE_BLOOD.fullmatch(t):
        return "T_blood_type", False, "血型代号"
    if t.isupper() and t.upper() in TECH_ABBR:
        return "T_tech_abbr", False, "技术缩写，保持英文"

    # —— 超短缩写：用户 2026-08-06 拍板，默认保持英文 ——
    # 多为化学元素符号 / SI 单位 / 语言代码（Ar/B/Cr/Go/K/h/m/s/Up/at 等），
    # 翻成中文反而难找、且界面空间受限；归入技术类保持英文，不再列为需人工。
    if len(t) <= 2:
        return "T_short_abbr", False, "超短缩写/代码(元素符号/SI单位/语言代码等)，保持英文"
    if ("{{" in t or "{%" in t) and len(t) > 120:
        return "M_jinja_doc", False, "Jinja 模板说明块，含代码"

    # —— 使用者可见文案 ——
    # HTML 富文本：2026-08-06 起可安全翻译。
    # translate_sentences.translate_smart() 采用「结构感知」路径：
    #   <pre> 代码块整段冻结 → 按标签切分 → 只把标签之间的自然语言送去机翻 → 原样拼回，
    #   并在返回前自检标签数是否与原文一致。机翻根本看不到标签，故不可能破坏结构。
    if TAG.search(t):
        return "U_html_rich", True, "HTML 富文本，按标签切分只翻文字，标签与代码块冻结"
    if PH.search(t):
        return "U_with_placeholder", True, "含 {0}/%s 变量的提示语，翻译时保护变量"
    words = re.findall(r"[A-Za-z]+", t)
    if len(words) == 1:
        return "U_single_word", True, "界面单词（按钮/标签/选项）"
    if len(words) <= 4:
        return "U_short_phrase", True, "界面短语（字段名/菜单项）"
    return "U_sentence", True, "完整句子（提示/说明/错误信息）"


CATEGORY_LABEL = {
    "T_fmt_symbol": "① 程序/技术 · 纯格式符号",
    "T_code_block": "① 程序/技术 · 代码示例块",
    "T_timezone": "① 程序/技术 · 时区标识",
    "T_filename": "① 程序/技术 · 文件名",
    "T_color_code": "① 程序/技术 · 颜色码",
    "T_version": "① 程序/技术 · 版本号",
    "T_snake_id": "① 程序/技术 · 字段名(snake_case)",
    "T_dotted_id": "① 程序/技术 · 模块路径/域名",
    "T_camel_id": "① 程序/技术 · 变量名(camelCase)",
    "T_framework_id": "① 程序/技术 · 框架内部字段",
    "T_tech_word": "① 程序/技术 · 技术术语",
    "T_paper_size": "① 程序/技术 · 纸张尺寸",
    "T_blood_type": "① 程序/技术 · 血型代号",
    "T_tech_abbr": "① 程序/技术 · 编程缩写",
    "T_short_abbr": "① 程序/技术 · 超短缩写(保持英文)",
    "M_jinja_doc": "③ 需人工判断 · Jinja 模板块",
    "U_html_rich": "② 使用者可见 · HTML 富文本",
    "U_with_placeholder": "② 使用者可见 · 含变量提示语",
    "U_single_word": "② 使用者可见 · 界面单词",
    "U_short_phrase": "② 使用者可见 · 界面短语",
    "U_sentence": "② 使用者可见 · 完整句子",
    "X_empty": "— 空",
}
