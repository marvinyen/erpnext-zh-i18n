"""容器内执行：把 /tmp/gap_translations_agnes.json 的译文写入 DB Translation(zh)。
upsert：已存在则更新 translated_text，否则插入。最后清翻译缓存并提交。
"""
import frappe, json

def run():
    lang = 'zh'
    path = '/tmp/gap_translations_agnes.json'
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    print('待写入:', len(data))

    inserted = updated = skipped = 0
    for src, zh in data.items():
        if not src or not zh:
            skipped += 1
            continue
        # 查是否已存在
        existing = frappe.db.get_value('Translation', {
            'language': lang, 'source_text': src, 'translated_text': zh
        })
        rec = frappe.db.get_value('Translation', {'language': lang, 'source_text': src}, 'name')
        if rec:
            frappe.db.set_value('Translation', rec, 'translated_text', zh, update_modified=False)
            updated += 1
        else:
            doc = frappe.new_doc('Translation')
            doc.language = lang
            doc.source_text = src
            doc.translated_text = zh
            doc.save(ignore_permissions=True)
            inserted += 1

    frappe.db.commit()
    print(f'inserted={inserted} updated={updated} skipped={skipped}')

    # 清缓存：merged_translations(shared) + lang_user_translations(shared=True) + local
    try:
        cache = frappe.cache()
        cache.hdel('merged_translations', lang)
        cache.hdel('lang_user_translations', lang)
        if hasattr(frappe.local, 'cache'):
            frappe.local.cache.delete('merged_translations')
            frappe.local.cache.delete('lang_user_translations')
    except Exception as e:
        print('cache clear warn:', e)
    print('DONE')
