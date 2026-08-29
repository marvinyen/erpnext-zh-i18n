import frappe, csv, json, re
def run():
    lang='zh'
    from frappe.translate import get_all_translations
    trans=get_all_translations(lang)
    # 大小写不敏感索引：lower_key -> 是否有中文译文
    ci={}
    for k,v in trans.items():
        if v and re.search(r'[一-鿿]',v):
            ci[k.lower()]=True
    untrans={}
    occ={}
    def ck(cat,s):
        if not s or not isinstance(s,str): return
        s=s.strip()
        if not s: return
        occ.setdefault(cat,[0,0]); occ[cat][0]+=1
        if not ci.get(s.lower()):
            untrans.setdefault(s,set()).add(cat); occ[cat][1]+=1
    # 枚举（同 audit_full）
    try: dts=frappe.get_all('DocType',pluck='name')
    except: dts=[]
    for dt in dts:
        try: meta=frappe.get_meta(dt)
        except: continue
        ck('doctype_name',dt)
        if getattr(meta,'module',None): ck('module',meta.module)
        for f in (meta.fields or []):
            if getattr(f,'label',None): ck('field_label',f.label)
            if getattr(f,'fieldtype',None)=='Select' and getattr(f,'options',None):
                for opt in f.options.split('\n'):
                    opt=opt.strip()
                    if opt and not opt.startswith('#') and not opt.startswith('['):
                        ck('select_option',opt)
        for a in (getattr(meta,'actions',[]) or []):
            if getattr(a,'label',None): ck('dt_action',a.label)
    for r in frappe.get_all('Report',fields=['name','report_name','module']):
        ck('report',r.get('report_name') or r.get('name'))
    for name in frappe.get_all('Workspace',pluck='name'):
        try: doc=frappe.get_doc('Workspace',name)
        except: continue
        if getattr(doc,'title',None): ck('workspace',doc.title)
    for nc in frappe.get_all('Number Card',fields=['name','label']):
        ck('number_card',nc.get('label') or nc.get('name'))
    for m in frappe.get_all('Module Def',pluck='name'): ck('module',m)
    for r in frappe.get_all('Role',pluck='name'): ck('role',r)
    for p in frappe.get_all('Print Format',pluck='name'): ck('print_format',p)
    for w in frappe.get_all('Web Form',fields=['name','title']): ck('web_form',w.get('title') or w.get('name'))
    try:
        for d in frappe.get_all('Dashboard',fields=['name','title']): ck('dashboard',d.get('title') or d.get('name'))
    except Exception: pass

    total_enum=sum(v[0] for v in occ.values()); total_un=sum(v[1] for v in occ.values())
    print('='*60)
    print('大小写不敏感全量审计 | 合并字典:',len(trans),'| 含中文键(ci):',len(ci))
    print('枚举候选:',total_enum,'| 真正未译(含中文比对后仍英文):',total_un,'| 唯一:',len(untrans))
    print('-'*60)
    for cat in sorted(occ): print(f'  {cat:18s} {occ[cat][0]:8d} / {occ[cat][1]:8d}')
    # 分类剩余
    def is_tech(s):
        if re.search(r'[一-鿿]',s): return False
        if ' ' in s.strip(): return False
        return True
    tech=[s for s in untrans if is_tech(s)]; trt=[s for s in untrans if not is_tech(s)]
    print('-'*60)
    print('剩余唯一中: 技术缩写(建议留英文)=',len(tech),' | 短语/单词(应译)=',len(trt))
    print('应译剩余样本:')
    for s in trt[:60]: print('  ',s)
    # 写出
    with open('/tmp/audit_ci_untranslated.csv','w',newline='',encoding='utf-8') as f:
        import csv as C
        w=C.writer(f); w.writerow(['source_text','categories'])
        for s,cats in untrans.items(): w.writerow([s,';'.join(sorted(cats))])
    print('DONE')
