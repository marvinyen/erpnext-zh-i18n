"""用 Agnes 高质量重译精炼清单(203条)，仅保留含中文的结果。
复用 translate_sentences 的 _agnes_once 调用形态与 ERP 系统提示。
"""
import csv, re, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from translate_sentences import translate_agnes, _agnes_once, AGNES_KEY

BRAND = {
    "arial", "comm10e", "helvetica neue", "office 365", "openldap", "sparkpost",
    "youtube", "vimeo", "google", "facebook", "geoapify", "keycloak", "gs1",
    "s256", "jane@example.com", "frankfurter.dev - v2", "test_folder", "old_parent",
    "inter",
}

def is_naming_series(s):
    if re.search(r'\.YYYY\.|\.YY\.|\.MM\.|#', s):
        return True
    if re.match(r'^[A-Z]{2,}(-[A-Z0-9]+)*-$', s.strip()):
        return True
    return False

def refined(src, do_tr):
    if do_tr is not True:
        return False
    s = src.strip()
    if '{' in s or '%' in s:
        return False
    if is_naming_series(s):
        return False
    if s.lower() in BRAND:
        return False
    return True

rows = []
with open(os.path.join(HERE, 'audit_true_gap.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        rows.append(r)

sources = []
seen = set()
for r in rows:
    if refined(r['source_text'], r['should_translate'].strip().lower() == 'true') and r['source_text'] not in seen:
        seen.add(r['source_text'])
        sources.append(r['source_text'])

print('精炼清单:', len(sources), '| AGNES_KEY:', 'OK' if AGNES_KEY else 'MISSING')

out = {}
needs_review = []
for i, s in enumerate(sources):
    tr, q, err = translate_agnes(s)
    if tr and re.search(r'[一-鿿]', tr):
        out[s] = tr
    else:
        needs_review.append((s, err))
    if (i + 1) % 25 == 0:
        print(f'  进度 {i+1}/{len(sources)}  已译 {len(out)}  待审 {len(needs_review)}')
        sys.stdout.flush()

with open('/tmp/gap_translations_agnes.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print('Agnes 已译(含中文):', len(out), '| 未译/留英文:', len(needs_review))
print('留英文样本:', [x[0] for x in needs_review][:40])
print('翻译样本:')
for s in list(out)[:30]:
    print(f'  {s!r} -> {out[s]!r}')
print('DONE')
