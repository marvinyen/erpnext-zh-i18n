"""精炼 + 机翻真正用户可见未译串（排除命名序列/品牌/占位符）。
读 audit_true_gap.csv -> 过滤 -> MyMemory 翻译 -> 写 /tmp/gap_translations.json
"""
import csv, re, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EMAIL = "jonnon45@gmail.com"

BRAND = {
    "arial", "comm10e", "helvetica neue", "office 365", "openldap", "sparkpost",
    "youtube", "vimeo", "google", "facebook", "geoapify", "keycloak", "gs1",
    "s256", "jane@example.com", "frankfurter.dev - v2", "test_folder", "old_parent",
    "inter",  # 字体名
}

def is_naming_series(s):
    if re.search(r'\.YYYY\.|\.YY\.|\.MM\.|#', s):
        return True
    if re.match(r'^[A-Z]{2,}(-[A-Z0-9]+)*-$', s.strip()):
        return True
    return False

def should_translate_row(src, do_tr):
    if do_tr is not True:
        return False
    s = src.strip()
    if '{' in s or '%' in s:
        return False  # 占位符/格式，保留
    if is_naming_series(s):
        return False
    if s.lower() in BRAND:
        return False
    return True

# ---- 读审计 ----
rows = []
with open(os.path.join(HERE, 'audit_true_gap.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        rows.append(r)

sources = []
seen = set()
for r in rows:
    do_tr = (r['should_translate'].strip().lower() == 'true')
    if should_translate_row(r['source_text'], do_tr) and r['source_text'] not in seen:
        seen.add(r['source_text'])
        sources.append(r['source_text'])

print('精炼后应译唯一串:', len(sources))

# ---- MyMemory 翻译 ----
CACHE = os.path.join(HERE, '.gap_cache.json')
cache = {}
if os.path.exists(CACHE):
    with open(CACHE, encoding='utf-8') as f:
        cache = json.load(f)

def translate(text):
    if text in cache:
        return cache[text]
    q = urllib.parse.quote(text)
    url = f"https://api.mymemory.translated.net/get?q={q}&langpair=en|zh-CN&email={EMAIL}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            out = data.get('responseData', {}).get('translatedText', '')
            if out and re.search(r'[一-鿿]', out) and out.strip().lower() != text.strip().lower():
                cache[text] = out
                return out
        except Exception as e:
            time.sleep(2)
    cache[text] = ''
    return ''

translated = {}
needs_review = []
for i, s in enumerate(sources):
    zh = translate(s)
    if zh:
        translated[s] = zh
    else:
        needs_review.append(s)
    if (i + 1) % 25 == 0:
        with open(CACHE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
        print(f'  进度 {i+1}/{len(sources)}  已译 {len(translated)}  待审 {len(needs_review)}')

with open(CACHE, 'w', encoding='utf-8') as f:
    json.dump(cache, f, ensure_ascii=False, indent=2)

with open('/tmp/gap_translations.json', 'w', encoding='utf-8') as f:
    json.dump(translated, f, ensure_ascii=False, indent=2)

print('已翻译:', len(translated), '| 待人工:', len(needs_review))
print('待人工样本:', needs_review[:30])
print('翻译样本:')
for s in list(translated)[:25]:
    print(f'  {s!r} -> {translated[s]!r}')
print('DONE')
