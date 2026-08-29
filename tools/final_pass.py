import csv, re, sys, os, json
sys.path.insert(0, '/Users/marvinyen/Documents/2026/00Marvin/2026/workbuddy/2026-08-05-13-10-13/erpnext/translations')
from classify_v3 import classify
from translate_sentences import translate_agnes  # 安全：该模块主逻辑有 __main__ 守卫

BRAND = {"arial","comm10e","helvetica neue","office 365","openldap","sparkpost","youtube",
"vimeo","google","facebook","geoapify","keycloak","gs1","s256","jane@example.com",
"frankfurter.dev - v2","test_folder","old_parent","inter","here","nomatim","sendgrid",
"xlsx","chrome","emacs","vim","vscode","wkhtmltopdf","javascript","meta","fairlogin",
"uidnext","uidvalidity","dle","skype id","youtube id","<head> html","psoa cost center"}
def isnaming(s):
    if re.search(r'\.YYYY\.|\.YY\.|\.MM\.|#', s): return True
    if re.match(r'^[A-Z]{2,}(-[A-Z0-9]+)*-$', s.strip()): return True
    return False

rows = list(csv.DictReader(open('/Users/marvinyen/Documents/2026/00Marvin/2026/workbuddy/2026-08-05-13-10-13/erpnext/translations/audit_ci_untranslated.csv', encoding='utf-8')))
cands = []
for r in rows:
    s = r['source_text'].strip()
    code, do_tr, note = classify(s)
    if do_tr and not isnaming(s) and s.lower() not in BRAND and '{' not in s and '%' not in s:
        cands.append(s)
print('待译短语:', len(cands))
out = {}
for s in cands:
    tr, q, err = translate_agnes(s)
    if tr and re.search(r'[一-鿿]', tr):
        out[s] = tr; print(f'  + {s!r} -> {tr!r}')
    else:
        print(f'  SKIP {s!r} ({err})')
json.dump(out, open('/tmp/gap_final.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('写入:', len(out))
