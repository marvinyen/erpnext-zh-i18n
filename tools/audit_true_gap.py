"""全量审计第三步：用权威分类器 classify_v3.classify 对两批未译串逐条判定。
批次 A = 本地 .po 空/自译条目（代码层）
批次 B = 容器内枚举的 DB 结构未译串（用户内容层）
输出：真正「应译却未译」的精确数字 + 分门别类 + CSV。
"""
import polib, csv, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify_v3 import classify

HERE = os.path.dirname(os.path.abspath(__file__))
PO_FILES = [("frappe", os.path.join(HERE, "frappe_zh.po")),
             ("erpnext", os.path.join(HERE, "erpnext_zh.po"))]

# ---- 收集批次 A：.po 空 / 自译 ----
batchA = []  # (app, msgid, reason)
for app, path in PO_FILES:
    po = polib.pofile(path)
    for e in po:
        m, s = e.msgid, e.msgstr
        if not s or not s.strip():
            batchA.append((app, m, 'empty'))
        elif s.strip() == m.strip():
            batchA.append((app, m, 'identity'))

# ---- 收集批次 B：容器内 DB 结构未译 ----
batchB = []  # (source, categories, kind)
with open(os.path.join(HERE, "audit_untranslated_zh.csv"), encoding='utf-8') as f:
    r = csv.DictReader(f)
    for row in r:
        batchB.append((row['source_text'], row['categories'], row['kind']))

# ---- 权威分类 ----
def cat_of(src):
    code, do_tr, note = classify(src)
    return code, do_tr, note

stats = {'A': {}, 'B': {}}
detail = []  # (batch, app/src, source, reason, code, do_tr)
for app, m, reason in batchA:
    code, do_tr, note = cat_of(m)
    stats['A'].setdefault(code, 0)
    stats['A'][code] += 1
    detail.append(('A', app, m, reason, code, do_tr))
for src, cats, kind in batchB:
    code, do_tr, note = cat_of(src)
    stats['B'].setdefault(code, 0)
    stats['B'][code] += 1
    detail.append(('B', cats, src, kind, code, do_tr))

# ---- 汇总：应译却未译 ----
truly_untranslated = [d for d in detail if d[5] is True]
keep_english = [d for d in detail if d[5] is False]

print('=' * 70)
print('批次 A (.po 代码层):', len(batchA), '条未译(空/自译)')
print('批次 B (DB 结构层):', len(batchB), '条未译(容器枚举)')
print('-' * 70)
print('【批次 A 分类分布】')
for code in sorted(stats['A']):
    print(f'  {code:18s} {stats["A"][code]:5d}')
print('【批次 B 分类分布】')
for code in sorted(stats['B']):
    print(f'  {code:18s} {stats["B"][code]:5d}')
print('-' * 70)
nA_tr = sum(1 for d in detail if d[0]=='A' and d[5] is True)
nB_tr = sum(1 for d in detail if d[0]=='B' and d[5] is True)
print(f'★ 真正「应译却未译」总数 = {len(truly_untranslated)}  (A代码层 {nA_tr} + B结构层 {nB_tr})')
print(f'  其中应保持英文(技术/缩写) = {len(keep_english)}')
print('=' * 70)
print('应译却未译 样本(前 80):')
for d in truly_untranslated[:80]:
    print(f'  [{d[0]}] {d[1]:14s} | {d[2][:60]}')

# 写 CSV
with open(os.path.join(HERE, 'audit_true_gap.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['batch', 'app_or_cat', 'source_text', 'reason', 'classify_code', 'should_translate'])
    for d in detail:
        w.writerow([d[0], d[1], d[2], d[3], d[4], d[5]])
print('CSV 已写', os.path.join(HERE, 'audit_true_gap.csv'), '行数', len(detail))
print('DONE')
