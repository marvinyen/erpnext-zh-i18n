import polib, re, csv

FILES = {
    'frappe': '/tmp/app_frappe_zh.po',
    'erpnext': '/tmp/app_erpnext_zh.po',
}

TECH_RE = re.compile(r'^[A-Z0-9_]{1,6}$')            # 纯大写缩写 ID/URL/API
HAS_VAR = re.compile(r'[\{\}<>%#\$]')                 # 含占位符/格式
HAS_CJK = re.compile(r'[一-鿿]')

def is_keep_english(s):
    if not s or not s.strip():
        return True
    if HAS_CJK.search(s):
        return False
    if HAS_VAR.search(s):
        return True
    if TECH_RE.match(s.strip()):
        return True
    # 含空格的短语视为可译；无空格纯英文单词可能是术语，保守标 keep
    # 但常见 UI 单词（Save/Submit/Cancel…）应译，故不在此保留
    return False

total_empty = total_identity = total_trans = 0
identity_rows = []   # (app, msgid, kind)
for app, path in FILES.items():
    po = polib.pofile(path)
    n_empty = n_id = n_tr = 0
    for e in po:
        msgid = e.msgid
        msgstr = e.msgstr
        if not msgstr or not msgstr.strip():
            n_empty += 1
            total_empty += 1
            continue
        if msgstr.strip() == msgid.strip():
            n_id += 1
            total_identity += 1
            kind = 'keep' if is_keep_english(msgid) else 'translatable'
            identity_rows.append((app, msgid, kind))
        else:
            n_tr += 1
            total_trans += 1
    print(f'{app:9s} total={len(po):6d}  empty={n_empty:6d}  identity(自译)={n_id:6d}  translated={n_tr:6d}')

print('-' * 60)
print(f'合计: empty={total_empty}  identity={total_identity}  translated={total_trans}')
keep = [r for r in identity_rows if r[2] == 'keep']
trans = [r for r in identity_rows if r[2] == 'translatable']
print(f'自译条目中: 建议保留英文(技术/缩写) = {len(keep)}  | 应译但未译(短语/单词) = {len(trans)}')
print('-' * 60)
print('应译但未译(自译) 样本(前 60):')
for app, msgid, kind in trans[:60]:
    print(f'  [{app}] {msgid}')

# 写出 CSV
with open('/tmp/po_identity_untranslated.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['app', 'msgid', 'kind'])
    for r in identity_rows:
        w.writerow(r)
print('CSV 已写 /tmp/po_identity_untranslated.csv  行数:', len(identity_rows))
print('DONE')
