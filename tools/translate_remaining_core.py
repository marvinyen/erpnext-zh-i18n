#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心模块补翻 v1 —— 半中半英 + 空译文 整句重译（复用 translate_sentences 机翻管线）

背景：
    之前 translate_sentences.py 只翻译「空译文」条目，导致「半中半英」（有译文但机翻只翻了一半）
    被 skipped_filled 跳过，成为残留。本脚本专门补这一刀：对核心业务模块里
    「空译文」或「半中半英」的条目，用纯英文 msgid 整句重译，覆盖现有译文。

复用：
    - classify_v3.classify       分类（技术类保持英文）
    - translate_sentences.translate_smart   HTML 结构感知机翻 + 占位符保护
    - translate_sentences.load_cache/save_cache/.translate_cache.json 去重缓存
    - translate_sentences.normalize_bom    BOM 归一化

用法：
    DRY_RUN=1 LIMIT=40 MYMEMORY_EMAIL=jonnon45@gmail.com python3 translate_remaining_core.py   # 试跑核对
    MYMEMORY_EMAIL=jonnon45@gmail.com TRANSLATE_BUDGET_WORDS=20000 python3 translate_remaining_core.py  # 全量
环境变量：
    DRY_RUN              1=只翻译打印不写文件
    LIMIT                限制处理条数（0=不限）
    CORE_MODULES         逗号分隔模块名（默认 accounts,stock,selling,buying,manufacturing,subcontracting）
    TRANSLATE_BUDGET_WORDS  单词预算（默认 20000）
    MYMEMORY_EMAIL       提升 MyMemory 额度
"""
import os
import re
import sys
import time
import json
import polib
import classify_v3
import translate_sentences as ts

BASE = os.path.dirname(os.path.abspath(__file__))
PO_FILE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "erpnext_zh.po")
DEFAULT_CORE = "accounts,stock,selling,buying,manufacturing,subcontracting"
CORE = set(os.environ.get("CORE_MODULES", DEFAULT_CORE).split(","))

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


def is_half(zh):
    return bool(zh) and any("\u4e00" <= c <= "\u9fff" for c in zh) and re.search(r"[A-Za-z]{2,}", zh)


# ===== 语境后处理（修正 MyMemory 不分区语境的明显错译）=====
# 会计语境：源文出现会计术语时，account 应译为「科目」；若机翻给了「账户」则改回。
# 邮箱/登录/用户语境：account 应译为「账户」；若机翻给了「科目」则改回。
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
    """保守语境校正：只在高度确信时改，避免误伤。返回校正后译文。"""
    if not zh:
        return zh
    s = src.lower()
    # 1) 会计语境：account 应为「科目」；若译文用「账户」且旁边有会计中文字，则改科目
    if any(k in s for k in ACCT_HARD):
        if "账户" in zh and any(c in zh for c in CJK_ACCT):
            zh = zh.replace("账户", "科目")
    # 2) 邮箱/登录/用户语境：account 应为「账户」；若译文用「科目」则改账户
    elif any(k in s for k in EMAIL_CTX):
        if "科目" in zh:
            zh = zh.replace("科目", "账户")
    # 3) Masters（ERP 主数据）被机翻成「硕士」→ 主数据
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
    return (not zh) or is_half(zh)          # 空 或 半中半英


def main():
    po = polib.pofile(PO_FILE)
    targets = [e for e in po if module_of(e) in CORE and should_redo(e)]
    from collections import Counter
    cnt = Counter(module_of(e) for e in targets)
    print(f"[统计] 核心模块待重译: {len(targets)} 条  DRY_RUN={DRY_RUN} LIMIT={LIMIT}")
    for k, v in cnt.most_common():
        print(f"   {k}: {v}")

    if DRY_RUN:
        targets = targets[:LIMIT] if LIMIT else targets[:30]

    cache = ts.load_cache()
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
        if tr:
            e.msgstr = ts.normalize_bom(tr)
            e.msgstr = context_fix(src, e.msgstr)
            cache[src] = e.msgstr
            done += 1
            words += len(re.findall(r"[A-Za-z]+", src))
            if DRY_RUN:
                print(f"  [DRY] {src!r}\n        -> {e.msgstr!r}")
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
        print(f"已保存 {PO_FILE}。新填 {done} 条 / {words} 词 / 失败 {len(fail)} / 耗时 {time.time()-t0:.0f}s")
    else:
        print(f"[DRY_RUN 结束] 试翻译 {done} 条，失败 {len(fail)}")


if __name__ == "__main__":
    main()
