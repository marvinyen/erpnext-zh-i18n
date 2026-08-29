import frappe, csv, json, re

def run():
    lang = 'zh'
    # 合并层 = .mo(apps) + DB Translation 表（DB 覆盖 .mo）
    from frappe.translate import get_all_translations
    trans = get_all_translations(lang)

    untrans = {}          # source -> set(categories)
    occ = {}              # category -> [enumerated, untranslated]
    def ck(cat, s):
        if not s or not isinstance(s, str):
            return
        s = s.strip()
        if not s:
            return
        occ.setdefault(cat, [0, 0])
        occ[cat][0] += 1
        t = trans.get(s)
        if t is None or t == '' or t == s:
            untrans.setdefault(s, set()).add(cat)
            occ[cat][1] += 1

    # ---------- 1. DocType 名 / 模块 / 字段标签 / Select 选项 ----------
    try:
        dts = frappe.get_all('DocType', pluck='name')
    except Exception as e:
        dts = []
        print('DocType list err', e)
    for dt in dts:
        try:
            meta = frappe.get_meta(dt)
        except Exception:
            continue
        ck('doctype_name', dt)
        if getattr(meta, 'module', None):
            ck('module', meta.module)
        for f in (meta.fields or []):
            if getattr(f, 'label', None):
                ck('field_label', f.label)
            # 仅 Select 的可见选项需翻译；Link 的 options 是 DocType 标识，不能翻
            if getattr(f, 'fieldtype', None) == 'Select' and getattr(f, 'options', None):
                for opt in f.options.split('\n'):
                    opt = opt.strip()
                    if opt and not opt.startswith('#') and not opt.startswith('['):
                        ck('select_option', opt)
        for a in (getattr(meta, 'actions', []) or []):
            if getattr(a, 'label', None):
                ck('dt_action', a.label)

    # ---------- 2. 报表 ----------
    try:
        for r in frappe.get_all('Report', fields=['name', 'report_name', 'module']):
            ck('report', r.get('report_name') or r.get('name'))
            if r.get('module'):
                ck('module', r['module'])
    except Exception as e:
        print('Report err', e)

    # ---------- 3. Workspace 标题 + content 内标签 ----------
    try:
        for name in frappe.get_all('Workspace', pluck='name'):
            try:
                doc = frappe.get_doc('Workspace', name)
            except Exception:
                continue
            if getattr(doc, 'title', None):
                ck('workspace', doc.title)
            content = getattr(doc, 'content', None)
            if isinstance(content, str):
                try:
                    content = json.loads(content)
                except Exception:
                    content = None
            if isinstance(content, dict):
                for card in (content.get('cards') or []):
                    for k in ('label', 'title', 'description'):
                        if card.get(k):
                            ck('workspace_card', card[k])
                for sc in (content.get('shortcuts') or []):
                    if sc.get('label'):
                        ck('workspace_shortcut', sc['label'])
    except Exception as e:
        print('Workspace err', e)

    # ---------- 4. Number Card ----------
    try:
        for nc in frappe.get_all('Number Card', fields=['name', 'label']):
            ck('number_card', nc.get('label') or nc.get('name'))
    except Exception as e:
        print('NumberCard err', e)

    # ---------- 5. 模块定义 ----------
    try:
        for m in frappe.get_all('Module Def', pluck='name'):
            ck('module', m)
    except Exception as e:
        print('ModuleDef err', e)

    # ---------- 6. 角色 ----------
    try:
        for r in frappe.get_all('Role', pluck='name'):
            ck('role', r)
    except Exception as e:
        print('Role err', e)

    # ---------- 7. 打印格式 ----------
    try:
        for p in frappe.get_all('Print Format', pluck='name'):
            ck('print_format', p)
    except Exception as e:
        print('PrintFormat err', e)

    # ---------- 8. Web Form ----------
    try:
        for w in frappe.get_all('Web Form', fields=['name', 'title']):
            ck('web_form', w.get('title') or w.get('name'))
    except Exception as e:
        print('WebForm err', e)

    # ---------- 9. Dashboard ----------
    try:
        for d in frappe.get_all('Dashboard', fields=['name', 'title']):
            ck('dashboard', d.get('title') or d.get('name'))
    except Exception as e:
        print('Dashboard err', e)

    # ---------- 汇总 ----------
    total_enum = sum(v[0] for v in occ.values())
    total_un = sum(v[1] for v in occ.values())
    print('=' * 60)
    print('语言层:', lang, '| 合并字典条目数(去重):', len(trans))
    print('枚举候选串总出现次数:', total_enum)
    print('未译(返回英文)出现次数:', total_un)
    print('未译唯一串数:', len(untrans))
    print('-' * 60)
    print('分门别类(枚举次数 / 未译次数):')
    for cat in sorted(occ.keys()):
        e, u = occ[cat]
        print(f'  {cat:18s} {e:8d} / {u:8d}')
    print('=' * 60)

    # 轻量分类：可译(含空格的短语/句子) vs 疑似技术缩写(纯短ASCII无空格)
    def is_tech(s):
        if re.search(r'[一-鿿]', s):
            return False
        if ' ' in s.strip():
            return False
        # 含空格的短语视为可译；无空格短串大概率技术缩写
        return True
    tech = [s for s in untrans if is_tech(s)]
    translatable = [s for s in untrans if not is_tech(s)]
    print('未译唯一串中: 疑似技术缩写(建议保留英文) =', len(tech),
          '| 真正可译(短语/句子) =', len(translatable))
    print('=' * 60)

    # 写出 CSV（去重未译串 + 类别）
    rows = []
    for s, cats in untrans.items():
        rows.append((s, ';'.join(sorted(cats)), 'tech' if is_tech(s) else 'translatable'))
    rows.sort(key=lambda r: (r[2], -len(r[1]), r[0]))
    with open('/tmp/audit_untranslated_zh.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['source_text', 'categories', 'kind'])
        for r in rows:
            w.writerow(r)
    print('CSV 已写 /tmp/audit_untranslated_zh.csv  行数:', len(rows))
    print('DONE')
