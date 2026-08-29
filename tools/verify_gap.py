import frappe, json, re
def run():
    lang='zh'
    data=json.load(open('/tmp/gap_translations_agnes.json',encoding='utf-8'))
    bad=[]
    ok=0
    for src,zh in data.items():
        got=frappe._(src,lang)
        if got==src or not re.search(r'[一-鿿]',got):
            bad.append((src,zh,got))
        else:
            ok+=1
    print('验证总数:',len(data),'| 已生效(返回中文):',ok,'| 仍英文/失败:',len(bad))
    for b in bad[:40]:
        print('  FAIL',b)
    print('DONE')
