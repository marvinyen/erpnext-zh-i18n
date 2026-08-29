import frappe, json, re
def run():
    lang='zh'
    data=json.load(open('/tmp/gap_translations_agnes.json',encoding='utf-8'))
    bad=[]
    ok=0
    for src,zh in data.items():
        # 大小写不敏感定位 DB 实际 source_text
        row=frappe.db.sql(
            "SELECT source_text,translated_text FROM `tabTranslation` WHERE language=%s AND LOWER(source_text)=LOWER(%s) LIMIT 1",
            (lang, src), as_dict=True)
        if not row:
            bad.append((src,zh,'NO_DB_ROW'))
            continue
        S=row[0]['source_text']
        got=frappe._(S,lang)
        if got==S or not re.search(r'[一-鿿]',got):
            bad.append((src,zh,got))
        else:
            ok+=1
    print('验证总数:',len(data),'| 已生效(返回中文):',ok,'| 仍失败:',len(bad))
    for b in bad[:50]:
        print('  FAIL',b)
    print('DONE')
