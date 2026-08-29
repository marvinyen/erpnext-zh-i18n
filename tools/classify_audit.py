#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全量枚举分类审计 v2：区分[程序/技术 不翻] vs [用户可见 需翻] vs [需人工判断]"""
import os, re, json, collections
import polib

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(HERE, "frappe_zh.po"), os.path.join(HERE, "erpnext_zh.po")]

PH = re.compile(r"(\{[^{}]*\}|%\([^)]*\)[sd]|%[sd])")
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
URL = re.compile(r"https?://\S+")

# —— 纯技术标识（程序内部用，绝不翻）——
RE_SNAKE   = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)+$")
RE_CAMEL   = re.compile(r"^[a-z]+([A-Z][a-z0-9]*)+$")
RE_DOTTED  = re.compile(r"^[a-zA-Z_]+(\.[a-zA-Z_]+)+$")
RE_FILE    = re.compile(r"^\S+\.(py|js|json|html|css|md|csv|png|svg|txt|xml)$", re.I)
RE_PAPER   = re.compile(r"^[AB]\d{1,2}$")
RE_BLOOD   = re.compile(r"^(A|B|AB|O)[+\-]$")
RE_HEX     = re.compile(r"^#[0-9a-fA-F]{3,8}$")
RE_VER     = re.compile(r"^v?\d+(\.\d+)+$")
RE_TZ      = re.compile(r"^(Africa|America|Antarctica|Arctic|Asia|Atlantic|Australia|Europe|Indian|Pacific|Etc|US|Canada|Brazil|Chile|Mexico)/")
TECH_ABBR  = {"CSS","JS","HTML","JSON","XML","SQL","API","URL","URI","UUID","CSV","PDF","PNG",
              "SVG","HTTP","HTTPS","CMD","DESC","ASC","UTC","GMT","ID","PK","FK","BFS","DFS",
              "RAM","CPU","SMTP","IMAP","POP","SSL","TLS","DNS","IP","CLI","SDK","YAML","JWT",
              "REST","GET","POST","PUT","PATCH","MB","KB","GB","PX","EM","REM"}

def classify(s):
    t = s.strip()
    if not t:
        return "X_empty"
    # 去掉占位符/标签/URL 后是否还有字母
    core = URL.sub("", TAG.sub("", PH.sub("", t))).strip()
    if not re.search(r"[A-Za-z]", core):
        return "T_fmt_symbol"          # 纯格式串/符号/仅占位符
    # 纯技术标识
    if RE_TZ.match(t):      return "T_timezone"
    if RE_FILE.fullmatch(t):return "T_filename"
    if RE_HEX.fullmatch(t): return "T_color"
    if RE_VER.fullmatch(t): return "T_version"
    if RE_SNAKE.fullmatch(t):  return "T_snake_id"
    if RE_DOTTED.fullmatch(t): return "T_dotted_id"
    if RE_CAMEL.fullmatch(t):  return "T_camel_id"
    if RE_PAPER.fullmatch(t):  return "T_paper_size"
    if RE_BLOOD.fullmatch(t):  return "T_blood_type"
    if t.upper() in TECH_ABBR and t.isupper(): return "T_tech_abbr"
    if len(t) <= 2:            return "M_too_short"      # Cr/Dr 等，需人工判定
    # Jinja 模板说明块：含大量代码，机翻会破坏
    if ("{{" in t or "{%" in t) and len(t) > 120:
        return "M_jinja_doc"
    # —— 以下都是用户可见文案 ——
    if TAG.search(t):       return "U_html_rich"          # 带标签，需保护标签后翻译
    if PH.search(t):        return "U_with_placeholder"   # 带 {0}/%s，需保护占位符
    words = re.findall(r"[A-Za-z]+", t)
    if len(words) == 1:     return "U_single_word"
    if len(words) <= 4:     return "U_short_phrase"
    return "U_sentence"

buckets = collections.defaultdict(list)
total = 0
for p in PO_FILES:
    if not os.path.exists(p):
        continue
    for e in polib.pofile(p):
        if e.msgid_plural or not e.msgid or not e.msgid.strip():
            continue
        if e.msgstr and e.msgstr.strip():
            continue
        total += 1
        buckets[classify(e.msgid)].append(e.msgid.strip())

tech   = sum(len(v) for k,v in buckets.items() if k.startswith("T_"))
user   = sum(len(v) for k,v in buckets.items() if k.startswith("U_"))
manual = sum(len(v) for k,v in buckets.items() if k.startswith("M_"))
print(f"===== 全量枚举审计 v2：空条目总数 {total} =====")
print(f"① 程序/技术(不翻)={tech}  ② 用户可见(要翻)={user}  ③ 需人工判断={manual}")
print(f"校验 {tech}+{user}+{manual}={tech+user+manual} {'✅一致' if tech+user+manual==total else '❌不一致'}\n")
for grp,label in (("T_","① 程序/技术 — 不翻"),("M_","③ 需人工判断"),("U_","② 用户可见 — 要翻")):
    print(f"---- {label} ----")
    for k in sorted([k for k in buckets if k.startswith(grp)], key=lambda x:-len(buckets[x])):
        ex = [x[:45] for x in sorted(set(buckets[k]))[:5]]
        print(f"  {k:20s}{len(buckets[k]):5d}  例: {ex}")
    print()
json.dump({k: sorted(set(v)) for k,v in buckets.items()},
          open(os.path.join(HERE,"classify_audit.json"),"w",encoding="utf-8"),
          ensure_ascii=False, indent=1)
