#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全量补翻 v3 —— 把 .po 里所有「空译文」整句重译，跑到 100% 覆盖。

设计要点（2026-08-11 修正）：
  - 【仅空译文算待翻】。品牌/技术名（YouTube / Arial / Javascript / Cost Center 等）
    留英文属软件翻译常态，视为「已完成」，不再因「半中半英」误判导致无限重翻。
  - 翻译 API 对品牌名返回原文不变(err='unchanged') → 接受英文原文，写回即完成。
  - 模型若把翻译请求当成「自我介绍」(返回 I'm Agnes / ERP 本地化专家 等废话) →
    视为 unchanged，退回英文原文，避免把废话写进 .po。
  - 去重缓存 .translate_cache.json：同一英文只翻一次。

用法：
  MYMEMORY_EMAIL=jonnon45@gmail.com TRANSLATE_BUDGET_WORDS=20000 \
    python3 translate_remaining_all.py erpnext_zh.po
  MYMEMORY_EMAIL=jonnon45@gmail.com TRANSLATE_BUDGET_WORDS=20000 \
    python3 translate_remaining_all.py frappe_zh.po
"""
import os
import re
import sys
import time
import polib
import classify_v3
import translate_sentences as ts
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    print("用法: python3 translate_remaining_all.py <PO_FILE>  (如 erpnext_zh.po / frappe_zh.po)")
    sys.exit(1)
PO_FILE = os.path.join(BASE, sys.argv[1]) if not os.path.isabs(sys.argv[1]) else sys.argv[1]

MODULES_ENV = os.environ.get("MODULES", "")
MODULES = set(m for m in MODULES_ENV.split(",") if m) if MODULES_ENV else None  # None=全模块

DRY_RUN = os.environ.get("DRY_RUN", "0") == "1"
LIMIT = int(os.environ.get("LIMIT", "0"))
BUDGET = int(os.environ.get("TRANSLATE_BUDGET_WORDS", "20000"))

ts.EMAIL = os.environ.get("MYMEMORY_EMAIL", "")
ts.BUDGET_WORDS = BUDGET
DELAY = ts.DELAY


def module_of(e):
    if not e.occurrences:
        return None
    p = e.occurrences[0][0].split("/")
    return p[1] if len(p) > 1 else p[0]


# ===== 语境后处理（保守校正机翻不分区语境的错译）=====
ACCT_HARD = [
    "bank", "ledger", "debit", "credit", "expense", "income", "asset", "liability",
    "payable", "receivable", "general ledger", "gl ", "journal", "voucher",
    "trial balance", "balance sheet", "profit", "loss", "cost center", "budget",
    "warehouse", "fiscal", "opening", "closing", "default account", "account head",
    "account type", "account name", "account balance", "account currency",
    "account number", "chart of account", "root account", "parent account",
    "contra account", "accounting", "account ",
]
EMAIL_CTX = [
    "email", "mail", "social", "login", "user account", "password", "oauth", "sso",
    "imap", "pop3", "smtp", "your account", "my account", "delete account",
    "create account",
]
CJK_ACCT = ["余额", "科目", "凭证", "账", "分录", "折旧", "摊销"]


def context_fix(src, zh):
    if not zh:
        return zh
    s = src.lower()
    if any(k in s for k in ACCT_HARD):
        if "账户" in zh and any(c in zh for c in CJK_ACCT):
            zh = zh.replace("账户", "科目")
    elif any(k in s for k in EMAIL_CTX):
        if "科目" in zh:
            zh = zh.replace("科目", "账户")
    if "masters" in s and "硕士" in zh:
        zh = zh.replace("硕士", "主数据")
    return zh


def should_redo(e):
    src = e.msgid.strip()
    if e.msgid_plural or not src:
        return False
    if not classify_v3.classify(src)[1]:   # 技术类/人工类保持英文
        return False
    zh = (e.msgstr or "").strip()
    # 仅「空译文」算待翻。品牌/技术名留英文属正常，视为完成。
    return not zh


REFUSAL = re.compile(
    r"I'?m\s+Agnes|language model|Sapiens AI|How can I help|translation expert|"
    r"developed by|happy to help|feel free|As an AI|I am an? (AI|ERP|language)|"
    r"localization translation"
)


def main():
    if not os.path.exists(PO_FILE):
        print(f"[错误] 找不到 {PO_FILE}")
        sys.exit(1)
    po = polib.pofile(PO_FILE)
    cache = ts.load_cache()
    targets = [e for e in po if (MODULES is None or module_of(e) in MODULES)
               and should_redo(e)]
    cnt = Counter(module_of(e) for e in targets)
    print(f"[统计] 待重译(空译文): {len(targets)} 条 (文件={os.path.basename(PO_FILE)}, 模块={'全' if MODULES is None else MODULES_ENV})")
    for k, v in cnt.most_common(20):
        print(f"   {k}: {v}")
    if not targets:
        print("[完成] 无空译文条目，可译部分覆盖率已达 100%。")
        return

    if DRY_RUN:
        targets = targets[:LIMIT] if LIMIT else targets[:30]

    done = 0
    words = 0
    quota = False
    fail = []
    t0 = time.time()
    for e in targets:
        src = e.msgid.strip()
        if src in cache:
            e.msgstr = cache[src]
            done += 1
            continue
        tr, q, err = ts.translate_smart(src)
        # 防模型把翻译请求当成「自我介绍」→ 退回英文原文
        if tr and REFUSAL.search(tr):
            tr, err = None, "unchanged"
        if tr:
            e.msgstr = ts.normalize_bom(tr)
            e.msgstr = context_fix(src, e.msgstr)
            cache[src] = e.msgstr                # 入缓存，后续直接复用（含品牌名留英文）
            done += 1
            words += len(re.findall(r"[A-Za-z]+", src))
            if DRY_RUN:
                print(f"  [DRY] {src!r}\n        -> {e.msgstr!r}")
            if done % 25 == 0:
                ts.save_cache(cache)
                if not DRY_RUN:
                    po.save(PO_FILE)
                print(f"  ...{done} 条 / {words} 词（已落盘）")
        elif err == "unchanged":
            # API 返回与原文相同（品牌/技术名如 YouTube/Arial/Office 365）→ 接受英文原文，视为完成
            e.msgstr = src
            cache[src] = src
            done += 1
            if done % 25 == 0:
                ts.save_cache(cache)
                if not DRY_RUN:
                    po.save(PO_FILE)
                print(f"  ...{done} 条 / {words} 词（已落盘）")
        elif q:
            quota = True
            print("[配额耗尽] 停止。")
            break
        else:
            fail.append((err, src))
            if DRY_RUN:
                print(f"  [FAIL {err}] {src!r}")
        if not DRY_RUN and words >= BUDGET:
            print(f"[达到单词预算 {BUDGET}] 停止。")
            break
        if not DRY_RUN:
            time.sleep(DELAY)

    if not DRY_RUN:
        po.save(PO_FILE)
        ts.save_cache(cache)
        print(f"已保存 {PO_FILE}。新填 {done} 条 / 失败 {len(fail)} / {words} 词 / 耗时 {time.time()-t0:.0f}s")
    else:
        print(f"[DRY_RUN 结束] 试翻译 {done} 条，失败 {len(fail)}")


if __name__ == "__main__":
    main()
