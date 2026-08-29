#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ERPNext/Frappe 简体中文翻译 · 句子级续跑（分类感知版 v3）

设计原则（用户确认）：
    「技术类的先不翻译，避免影响软件，只翻译确定给使用者看的句子」

分类策略（与 classify_audit.py 完全一致，全量枚举可校验）：
  ① T_* 程序/技术类  -> 保持英文，绝不翻译（纯格式串、编程缩写、纸张尺寸、
                        Frappe 钩子/字段名、血型、服务域名、时区、文件名、色值、版本号）
  ② M_* 需人工判断    -> 保持英文（超短缩写 Cr/L/M/h/s、Jinja 模板说明块）
  ③ U_html_rich      -> 保持英文（含 HTML 标签的富文本，机翻有破坏标签风险）
  ④ 其余 U_*         -> 机器翻译（纯句子/短语/单词/含 {0} 变量的提示）

特性：
- 变量保护：{0}/%s/%(name)s 等先用私有区哨兵暂替，翻译后还原，绝不破坏程序变量。
- 去重缓存：同一英文只调一次 API，重复条目复用译文，显著节省每日额度。
- 可续跑：已填充(msgstr 非空)的条目跳过，配合每日定时任务从断点继续。
- 配额感知：MyMemory 429「当日额度耗尽」立即优雅停止；若只是「频率限流」则退避重试。
- 落盘可靠：无论正常结束还是被预算/配额中断，统一保存内存中的 po 对象
  （绝不从磁盘重载，避免覆盖丢失本轮译文）。
- 幂等安全：只填空条目，不改动已有译文。

产出文件：
    translations_kept_english.csv  保持英文的完整清单（一次性生成，含分类标注）
    translations_review_needed.csv 仅"机翻失败"条目（少量，去重追加）
    translations_data_v4.jsonl     全部已有译文，供入库 tabTranslation 使用

用法：
    python3 translate_sentences.py
环境变量：
    TRANSLATE_BUDGET_WORDS  本轮单词预算（默认 4500；设 MYMEMORY_EMAIL 后建议 20000）
    MYMEMORY_EMAIL          填邮箱可把免费额度从 5000 词/天提升到 25000 词/天
"""
import os
import re
import csv
import time
import json
import urllib.parse
import urllib.request
import urllib.error
import polib

BASE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [os.path.join(BASE, "frappe_zh.po"), os.path.join(BASE, "erpnext_zh.po")]
REVIEW_CSV = os.path.join(BASE, "translations_review_needed.csv")
KEPT_CSV = os.path.join(BASE, "translations_kept_english.csv")
FULL_JSONL = os.path.join(BASE, "translations_data_v4.jsonl")
CACHE_JSON = os.path.join(BASE, ".translate_cache.json")

EMAIL = os.environ.get("MYMEMORY_EMAIL", "")
AGNES_KEY = os.environ.get("AGNES_API_KEY") or os.environ.get("AGNES_TOKEN", "")
BUDGET_WORDS = int(os.environ.get("TRANSLATE_BUDGET_WORDS", "4500"))
DELAY = 0.5  # 礼貌限速

SENT_PREFIX = "\ue000"
SENT_SUFFIX = "\ue001"

# ============ 分类器 ============
# 【重要】统一使用 classify_v3.py 的分类器，禁止在本文件复制一份。
# 历史教训：本文件曾自带一份分类逻辑，与审计脚本不一致，导致
#          "审计说 140 条需人工、实际清单却有 988 条" 的严重偏差。
from classify_v3 import classify as _classify_v3, normalize_bom  # noqa: E402

PH = re.compile(r"(\{[^{}]*\}|%\([^)]*\)[sd]|%\d*\$?[sd]|\$\{[^\}]*\})")
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
URL = re.compile(r"https?://\S+")

# 句中内嵌的技术标识：句子要翻，但这些片段必须原样保留
#   `file_name`  "depends_on"  site_config.json  frappe.db.get_value
INLINE_TECH = re.compile(
    r"("
    r"`[^`]+`"                                                       # `file_name`
    r"|\"[a-z][a-z0-9]*(?:_[a-z0-9]+)+\""                            # "depends_on"
    r"|\b[\w\-]+\.(?:py|js|json|html|css|md|csv|xml|cfg|ini|yaml|yml)\b"  # site_config.json
    r"|\bfrappe(?:\.[a-z_]+)+"                                       # frappe.db.get_value
    r")"
)

# ---- 句中内嵌的「代码片段」：说明文字要翻，代码示例一个字符都不能动 ----
# 用户 2026-08-06 确认方案：混合型条目「保护代码只翻说明」。
# 触发场景：
#   Simple Python Expression, Example: status == 'Open' and type == 'Bug'
#   JavaScript Format: frappe.query_reports['REPORTNAME'] = {}
#   Example: {{ subject }}
#   List as [{"label": _("Jobs"), "route":"jobs"}]
# 顺序敏感：越长越具体的模式必须排在前面，否则会被短模式先切碎。
INLINE_CODE = re.compile(
    r"("
    r"\{\{.*?\}\}"                                     # {{ jinja }}
    r"|\{%.*?%\}"                                      # {% jinja %}
    r"|\[\s*\{.*?\}\s*\]"                              # [{"label": ...}]
    r"|\{\s*[\"'][^\"']+[\"']\s*:.*?\}"                # {"key": value}
    r"|\b_\(\s*[\"'][^\"']*[\"']\s*\)"                 # _("Jobs")
    r"|\b[A-Za-z_]\w*(?:\.\w+)*\[[\"'][^\"']*[\"']\]"  # obj['KEY']
    r"|\b[a-z_]\w*(?:\.[a-z_]\w+)+\s*\([^)]*\)"        # doc.get_formatted("x")
    r"|\{\s*[a-z-]+\s*:[^{}]*\}"                       # { text-align: left; }
    r"|\b\w+\s*(?:==|!=|>=|<=)\s*[\"'][^\"']*[\"']"    # status == 'Open'
    r"|&&|\|\|"                                        # 逻辑运算符
    r")",
    re.S,
)

# 整段跳过、绝不送去机翻的代码块。
# 只冻结块级 <pre>：行内 <code>xxx</code> 交给标签切分自然处理，
# 否则同一行里的说明文字会因为片段含冻结标记而被整体跳过（漏翻）。
CODE_BLOCK = re.compile(r"<pre\b.*?</pre>", re.S | re.I)

# 保护正则 = 代码片段 + 占位符 + 句中技术标识（代码片段优先级最高）
PROTECT = re.compile(
    "|".join([INLINE_CODE.pattern, PH.pattern, INLINE_TECH.pattern]), re.S
)


def classify(s):
    """兼容旧调用：只返回类别码（真值判断统一交给 classify_v3）"""
    return _classify_v3(s)[0]


def should_translate(s):
    """唯一判定入口：是否需要机器翻译"""
    return _classify_v3(s)[1]


# ============ 变量与技术标识保护 ============
# 实测结论（MyMemory en|zh-CN 往返测试）：
#   {0} / [[0]] / XX0XX  -> 原样保留 ✅
#   #0#  -> 变成 "# 0 #"  ❌   %0 -> 变成 "% 0" ❌   私有区字符 \ue000 -> 被吞掉 ❌
# 故统一用 XX<n>XX 令牌，并在还原时容忍机翻插入的空格。
# 保护范围：占位符 {0}/%s  +  句中技术标识 `file_name` / "depends_on" / site_config.json
def protect(s):
    toks = []
    def _sub(m):
        toks.append(m.group(0))
        return f"XX{len(toks)-1}XX"
    return PROTECT.sub(_sub, s), toks


def restore(s, toks):
    # 倒序还原：确保 XX10XX 先于 XX1XX 被处理，避免前缀吞并
    for i in range(len(toks) - 1, -1, -1):
        p = toks[i]
        # 容错还原：XX0XX / XX 0 XX / xx0xx 都能还原
        s = re.sub(rf"[Xx]\s*[Xx]\s*{i}\s*[Xx]\s*[Xx]", lambda _m, p=p: p, s)
    return s


def parse_reset(body):
    m = re.search(r"NEXT AVAILABLE IN\s+(\d+)\s*HOURS?\s*(\d+)\s*MINUTES?", body or "")
    return f"{m.group(1)}小时{m.group(2)}分钟" if m else "约 24 小时内"


def translate(text):
    """统一翻译入口：Agnes 主源（无限额度，带重试），失败则回退 MyMemory 辅源。
    返回 (译文, quota_exhausted, err_info)。quota_exhausted 基本恒为 False（Agnes 无限额度）。"""
    if AGNES_KEY:
        tr, q, err = translate_agnes(text)   # Agnes 内部已含重试，应对偶发 None 抖动
        if tr:
            return tr, False, ""
        # Agnes 失败/偶发抖动耗尽重试 -> 回退 MyMemory 辅源
    return translate_mymemory(text)


def translate_mymemory(text):
    """MyMemory 辅源（有限额度）。仅作 Agnes 的兜底，失败即返回，不再二次降级 Agnes。"""
    t, toks = protect(text)
    q = urllib.parse.quote(t)
    url = f"https://api.mymemory.translated.net/get?q={q}&langpair=en|zh-CN"
    if EMAIL:
        url += "&de=" + urllib.parse.quote(EMAIL)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    last_err = ""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.load(r)
            status = data.get("responseStatus")
            if status != 200:
                return None, False, f"status {status}: {str(data.get('responseDetails',''))[:100]}"
            tr = data.get("responseData", {}).get("translatedText", "")
            quota = bool(data.get("quotaFinished"))
            tr = restore(tr, toks).strip()
            if not tr:
                return None, quota, "empty"
            if tr.strip() == text.strip():
                return None, quota, "unchanged"
            # 安全校验：所有原始变量必须完好回到译文中，否则判失败（宁可不翻也不破坏程序）
            for p in toks:
                if p not in tr:
                    return None, quota, "placeholder_lost"
            if re.search(r"[Xx]\s*[Xx]\s*\d+\s*[Xx]\s*[Xx]", tr):
                return None, quota, "token_left"
            tr = normalize_bom(tr)   # BOM 例外：统一为「物料清单」（机翻/受保护令牌都覆盖）
            return tr, quota, ""
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode(errors="replace")
            except Exception:
                pass
            if e.code == 429:
                # 辅源额度耗尽：直接返回失败（不令任务停止，Agnes 主源无限额度）
                return None, False, "mymemory_quota:" + parse_reset(body)
            last_err = f"HTTP {e.code}"
            time.sleep(2 + attempt * 2)
        except Exception as e:
            last_err = str(e)[:100]
            time.sleep(2 + attempt * 2)
    return None, False, last_err


def translate_agnes(text, retries=2):
    """Agnes 主翻译源（agnes-2.0-flash，无限额度）。带重试应对偶发 None 抖动。
    返回 (译文, quota_exhausted, err_info)。"""
    if not AGNES_KEY:
        return None, False, "no_agnes_key"
    last_err = ""
    for attempt in range(retries + 1):
        tr, q, err = _agnes_once(text)
        if tr:
            return tr, False, ""
        last_err = err
        if attempt < retries:
            time.sleep(1 + attempt)   # 轻量退避重试
    return None, False, last_err


def _agnes_once(text):
    """单次 Agnes 调用（被 translate_agnes 重试包装调用）。"""
    t, toks = protect(text)
    payload = json.dumps({
        "model": "agnes-2.0-flash",
        "messages": [
            {"role": "system", "content": (
                "你是专业的 ERP 软件本地化翻译专家，把用户界面英文翻译成简体中文。"
                "规则：1) 只输出译文，不要任何解释、不要引号包裹；"
                "2) 保持所有占位符原样不变：{0} {1} %s %d 以及 <tag> HTML 标签；"
                "3) 会计语境中 Account 译为『科目』，Masters 译为『主数据』，Submit 译为『提交』；"
                "4) 若原文已是中文或无意义符号，原样返回。"
            )},
            {"role": "user", "content": t}
        ],
        "temperature": 0.3,
        "max_tokens": 2048,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://apihub.agnes-ai.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {AGNES_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            data = json.load(r)
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        content = content.strip().strip('"').strip("'").strip()
        tr = restore(content, toks).strip()
        if not tr:
            return None, False, "agnes_empty"
        if tr.strip() == text.strip():
            return None, False, "agnes_unchanged"
        for p in toks:
            if p not in tr:
                return None, False, "placeholder_lost"
        if re.search(r"[Xx]\s*[Xx]\s*\d+\s*[Xx]\s*[Xx]", tr):
            return None, False, "token_left"
        tr = normalize_bom(tr)
        return tr, False, ""
    except Exception as e:
        return None, False, f"agnes_err:{str(e)[:80]}"


# ============ HTML 结构感知翻译 ============
# 历史教训（2026-08-06）：把整段 HTML 帮助文档丢给 MyMemory，返回的译文里
#   <pre><code>{{ doc.x }}</code></pre> 变成 "0} &lt; br &gt;"，
#   CSS 的 { text-align: left; } 变成 "0"，HTML 标签数从 58 掉到 31。
# 根因：机翻会重排/吞掉它看不懂的符号。唯一可靠解法是**根本不让它看到这些符号**。
# 做法：代码块整段冻结 → 按标签切分 → 只把标签之间的自然语言送去翻 → 原样拼回。
# 如此 HTML 标签数必然一致，P2 类问题在结构上被消灭。
FREEZE = "\x00CB{}\x00"


def translate_smart(text):
    """返回 (译文, quota_exhausted, err_info)。含 HTML 时走结构感知路径。"""
    if len(text) < 150 or not TAG.search(text):
        return translate(text)

    # 1) 代码块整段冻结，绝不送去机翻
    blocks = []

    def _freeze(m):
        blocks.append(m.group(0))
        return FREEZE.format(len(blocks) - 1)

    body = CODE_BLOCK.sub(_freeze, text)

    # 2) 按标签切分：parts 是文本片段，tags 是标签，len(parts) == len(tags) + 1
    parts, tags = TAG.split(body), TAG.findall(body)
    out, ok, fail = [], 0, 0
    # 行内代码容器：其内部文本是技术标识，一律不翻（<code>data-fieldtype</code>）
    verbatim_open = re.compile(r"<\s*(code|kbd|samp|var|tt)\b", re.I)

    for i, seg in enumerate(parts):
        seg_out = seg
        in_verbatim = i > 0 and bool(verbatim_open.match(tags[i - 1]))
        translatable = (
            "\x00" not in seg
            and not in_verbatim
            and len(re.findall(r"[A-Za-z]+", seg)) >= 2
            and should_translate(seg.strip())   # 分类器兜底：技术标识不翻
        )
        if translatable:
            tr, quota, _err = translate(seg)
            if quota:
                return None, True, "quota_during_html"
            if tr:
                seg_out, ok = tr, ok + 1
            else:
                fail += 1
            time.sleep(DELAY)
        out.append(seg_out)
        if i < len(tags):
            out.append(tags[i])

    result = "".join(out)

    # 3) 还原代码块
    for i, blk in enumerate(blocks):
        result = result.replace(FREEZE.format(i), blk)

    if ok == 0:
        return None, False, "html_all_failed"
    if fail > ok:
        return None, False, f"html_mostly_failed({fail}/{ok + fail})"
    # 结构自检：标签数必须与原文完全一致，否则拒绝入库
    if len(TAG.findall(result)) != len(TAG.findall(text)):
        return None, False, "html_tag_count_mismatch"
    return result, False, ""


def build_kept_english_once():
    """一次性生成「保持英文」完整清单（技术类 + 需人工判断 + HTML 富文本）。"""
    rows = []
    seen = set()
    for po_path in PO_FILES:
        if not os.path.exists(po_path):
            continue
        for e in polib.pofile(po_path):
            if e.msgid_plural or not e.msgid or not e.msgid.strip():
                continue
            if e.msgstr and e.msgstr.strip():
                continue
            src = e.msgid.strip()
            cat = classify(src)
            if not should_translate(src) and src not in seen:
                seen.add(src)
                rows.append((cat, os.path.basename(po_path), src))
    with open(KEPT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "po_file", "source_en", "说明"])
        note = {
            "T_fmt_symbol": "纯格式/符号串（数字格式、运算符）",
            "T_tech_abbr": "编程术语缩写",
            "T_paper_size": "纸张尺寸代码",
            "T_snake_id": "Frappe 钩子/字段名（程序标识符）",
            "T_blood_type": "血型代码",
            "T_dotted_id": "服务域名",
            "T_timezone": "时区标识",
            "T_filename": "文件名",
            "T_color": "颜色值",
            "T_version": "版本号",
            "T_camel_id": "程序标识符",
            "T_short_abbr": "超短缩写/代码(元素符号/SI单位等)，保持英文",
            "M_jinja_doc": "Jinja 模板说明块，含代码",
            "U_html_rich": "含 HTML 标签的富文本，避免机翻破坏标签",
        }
        for cat, po, src in rows:
            w.writerow([cat, po, src, note.get(cat, "")])
    return len(rows)


def load_cache():
    if os.path.exists(CACHE_JSON):
        try:
            return json.load(open(CACHE_JSON, encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_cache(c):
    try:
        json.dump(c, open(CACHE_JSON, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass


def main():
    if not os.path.exists(KEPT_CSV):
        n = build_kept_english_once()
        print(f"[一次性生成] 保持英文清单 {n} 条 -> {os.path.basename(KEPT_CSV)}")

    existing = set()
    if os.path.exists(REVIEW_CSV):
        with open(REVIEW_CSV, encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                if len(row) >= 2 and row[0] != "category":
                    existing.add(row[1])

    cache = load_cache()
    cache_hits = 0
    mt_failed = []
    translated = 0
    words_done = 0
    skipped_filled = 0
    skipped_tech = 0
    quota_hit = budget_hit = False
    reset_info = ""
    t0 = time.time()

    pos = {}
    try:
        for po_path in PO_FILES:
            if not os.path.exists(po_path):
                continue
            po = polib.pofile(po_path)
            pos[po_path] = po
            print(f"\n=== {os.path.basename(po_path)} ({len(po)} 条) ===", flush=True)
            for entry in po:
                if entry.msgid_plural or not entry.msgid or not entry.msgid.strip():
                    continue
                if entry.msgstr and entry.msgstr.strip():
                    skipped_filled += 1
                    continue
                src = entry.msgid.strip()
                cat = classify(src)
                if not should_translate(src):
                    skipped_tech += 1          # 技术类/人工类：保持英文
                    continue

                if src in cache:               # 去重缓存命中，不消耗额度
                    entry.msgstr = cache[src]
                    translated += 1
                    cache_hits += 1
                    continue

                tr, quota, err = translate_smart(src)
                if tr:
                    entry.msgstr = tr
                    cache[src] = tr
                    translated += 1
                    words_done += len(re.findall(r"[A-Za-z]+", src))
                    # 定期落盘：进程若被系统中断也不丢进度（沙箱会杀长时间后台进程）
                    if translated % 25 == 0:
                        save_cache(cache)
                        for _p, _po in pos.items():
                            _po.save(_p)
                        print(f"  ...已翻 {translated} 条 / {words_done} 词（已落盘）", flush=True)
                    time.sleep(DELAY)
                elif quota:
                    quota_hit = True
                    reset_info = err
                    print(f"  [配额耗尽] 停止本轮。预计重置: {reset_info}", flush=True)
                    break
                else:
                    if src not in existing:
                        mt_failed.append(("mt_failed:" + (err or "err"), src))

                if words_done >= BUDGET_WORDS:
                    budget_hit = True
                    print(f"  [达到单词预算 {BUDGET_WORDS}] 停止本轮", flush=True)
                    break
            if quota_hit or budget_hit:
                break
    except KeyboardInterrupt:
        print("\n[中断] 正在保存已完成的进度...", flush=True)

    # 统一落盘（用内存对象，避免丢失本轮译文）
    for po_path, po in pos.items():
        po.save(po_path)
    save_cache(cache)
    print(f"  已保存 {len(pos)} 个 .po，本轮新填 {translated} 条（其中缓存复用 {cache_hits} 条）")

    if mt_failed:
        newf = not os.path.exists(REVIEW_CSV)
        with open(REVIEW_CSV, "a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            if newf:
                w.writerow(["category", "source_en", "translation_zh(待填写)"])
            added = 0
            for cat, src in mt_failed:
                if src not in existing:
                    w.writerow([cat, src, ""])
                    existing.add(src)
                    added += 1
        print(f"  追加 {added} 条机翻失败到 {os.path.basename(REVIEW_CSV)}")

    # 重新生成完整译文 JSONL（从磁盘读，确保两文件都完整）
    n = 0
    with open(FULL_JSONL, "w", encoding="utf-8") as f:
        for po_path in PO_FILES:
            if not os.path.exists(po_path):
                continue
            for entry in polib.pofile(po_path):
                if (entry.msgstr and entry.msgstr.strip() and entry.msgid
                        and entry.msgid.strip() and not entry.msgid_plural):
                    f.write(json.dumps([entry.msgid, entry.msgstr], ensure_ascii=False) + "\n")
                    n += 1
    print(f"  完整译文 JSONL: {os.path.basename(FULL_JSONL)} ({n} 条)")

    # 剩余待翻统计
    remain = 0
    for po_path in PO_FILES:
        if not os.path.exists(po_path):
            continue
        for e in polib.pofile(po_path):
            if e.msgid_plural or not e.msgid or not e.msgid.strip():
                continue
            if e.msgstr and e.msgstr.strip():
                continue
            if should_translate(e.msgid.strip()):
                remain += 1

    dt = time.time() - t0
    print("\n=== 本轮汇总 ===", flush=True)
    print(f"新填充: {translated} 条（API 翻译 {translated-cache_hits} / 缓存复用 {cache_hits}）")
    print(f"跳过-已有译文: {skipped_filled} | 跳过-技术类保持英文: {skipped_tech} | 机翻失败: {len(mt_failed)}")
    print(f"本轮词量: {words_done} / 预算 {BUDGET_WORDS} | 耗时: {dt:.1f}s")
    print(f"★ 剩余待机翻: {remain} 条")
    if quota_hit:
        print(f"【今日 MyMemory 额度已耗尽，约 {reset_info} 后重置】明日定时任务自动续跑。")
    elif budget_hit:
        print("【已达本轮单词预算】明日定时任务自动续跑（已翻的会跳过）。")
    elif remain == 0:
        print("🎉【全部用户可见文案已翻译完成】可执行入库：编译 .mo → 写 tabTranslation → docker cp → 重启容器。")


if __name__ == "__main__":
    main()
