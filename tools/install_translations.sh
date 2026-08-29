#!/bin/bash
# ERPNext 简体中文翻译 + 权限恢复脚本 (v6)
#
# 重要：
# 1. Frappe v16 翻译优先从 tabTranslation 数据库表读取，必须导入数据库
# 2. System Manager 权限需覆盖 4 类权限载体：DocType / Workspace / Report / Page
#    每条必须含完整字段 (parentfield='permissions', parenttype 正确)
#    否则 Meta 缓存不加载权限，前端报"权限不足"
# 3. 需清理 parenttype='DocPerm' 等非法/孤儿记录，避免脏数据
# 4. ⚠️ Report 权限走 tabHas Role 表（不走 tabDocPerm）！
#    Report.is_permitted() 查的是 "Has Role" 子表的角色列表
#    如果 Report 设了角色限制但不包含 System Manager → 报"没有访问报告"
#    必须给所有有 Has Role 限制的 Report 补上 System Manager
#
# 用法：bash erpnext/translations/install_translations.sh
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR/.."   # erpnext/

# 优先选用已安装 polib 的 python (系统 python3 可能缺 polib)
if $PY -c "import polib" 2>/dev/null; then PY=python3
elif [ -x /Users/marvinyen/.workbuddy/binaries/python/envs/default/bin/python ] && /Users/marvinyen/.workbuddy/binaries/python/envs/default/bin/python -c "import polib" 2>/dev/null; then PY=/Users/marvinyen/.workbuddy/binaries/python/envs/default/bin/python
else echo "错误：未找到带 polib 的 python，请先 pip install polib" >&2; exit 1; fi

FRAPPE_PO="$DIR/frappe_zh.po"
ERPNEXT_PO="$DIR/erpnext_zh.po"

if [ ! -f "$FRAPPE_PO" ] || [ ! -f "$ERPNEXT_PO" ]; then
  echo "错误：找不到翻译文件 $FRAPPE_PO 或 $ERPNEXT_PO" >&2
  exit 1
fi

echo "[1/8] 生成 SQL 导入文件..."
$PY -c "
import re, uuid, sys
sys.path.insert(0, '.')
from po_to_sql import po_to_sql
po_to_sql('$DIR/frappe_zh.po', '$DIR/frappe_zh.sql', 'zh')
po_to_sql('$DIR/erpnext_zh.po', '$DIR/erpnext_zh.sql', 'zh')
"

echo "[1.5/8] ★ 深度填充 .po 空翻译 (大幅扩充词表 + 递归组合, 就地回写 .po)..."
$PY "$DIR/fill_translations_v4.py"

echo "[2/8] 编译 .po -> .mo 并复制所有翻译文件到容器..."
$PY -c "
import polib, struct
for name in ['frappe_zh', 'erpnext_zh']:
    po = polib.pofile(f'$DIR/{name}.po')
    mo_path = f'$DIR/{name}.mo'
    po.save_as_mofile(mo_path)
    # Fix endianness: polib writes BE magic but LE data
    with open(mo_path, 'rb') as f:
        data = bytearray(f.read())
    if data[:4] == b'\xde\x12\x04\x95':
        struct.pack_into('<I', data, 0, 0x95012bde)
        with open(mo_path, 'wb') as f:
            f.write(data)
    print(f'  {name}.mo OK ({len(po)} entries)')
"
docker cp "$FRAPPE_PO"          erpnext-backend-1:/home/frappe/frappe-bench/apps/frappe/frappe/locale/zh.po
docker cp "$DIR/frappe_zh.mo"   erpnext-backend-1:/home/frappe/frappe-bench/apps/frappe/frappe/locale/zh.mo
docker cp "$ERPNEXT_PO"         erpnext-backend-1:/home/frappe/frappe-bench/apps/erpnext/erpnext/locale/zh.po
docker cp "$DIR/erpnext_zh.mo"  erpnext-backend-1:/home/frappe/frappe-bench/apps/erpnext/erpnext/locale/zh.mo

echo "[3/8] 复制 SQL 文件到容器..."
docker cp "$DIR/frappe_zh.sql"    erpnext-backend-1:/tmp/frappe_zh.sql
docker cp "$DIR/erpnext_zh.sql"   erpnext-backend-1:/tmp/erpnext_zh.sql

echo "[4/8] ★ 导入翻译到数据库 (tabTranslation 表)..."
docker-compose -p erpnext exec -T backend bash -c "cd /home/frappe/frappe-bench && echo \"exec(open('/tmp/run_sql_import.py').read())\" | bench --site localhost console" <<'PYEOF'
import MySQLdb, uuid
conn = MySQLdb.connect(host='db', user='root', password='erpnext2026',
                       database='localhost', charset='utf8mb4')
cur = conn.cursor()
total = 0
for f in ['/tmp/frappe_zh.sql','/tmp/erpnext_zh.sql']:
    n = 0
    for line in open(f):
        line = line.strip()
        if not line:
            continue
        try:
            cur.execute(line)
            n += 1
        except:
            pass
        if n % 500 == 0:
            conn.commit()
            print(f'  ...{n}')
    conn.commit()
    total += n
    print(f'{f}: {n} rows imported')
cur.close()
conn.close()
print(f'Total: {total} translations in DB')
PYEOF

echo "[4.5/8] ★ 补全缺失翻译 (参数化导入 v4 译文, NOT EXISTS 防重复)..."
docker cp "$DIR/translations_data_v4.jsonl" erpnext-backend-1:/tmp/translations_data_v4.jsonl
docker-compose -p erpnext exec -T backend bash -c "cd /home/frappe/frappe-bench && bench --site localhost console" <<'PYEOF'
import MySQLdb, json
conn = MySQLdb.connect(host='db', user='root', password='erpnext2026', database='localhost', charset='utf8mb4')
cur = conn.cursor()
sql = ("INSERT INTO tabTranslation (name, language, source_text, translated_text) "
       "SELECT UUID(), 'zh', %s, %s FROM DUAL "
       "WHERE NOT EXISTS (SELECT 1 FROM tabTranslation t WHERE t.language='zh' AND t.source_text=%s)")
ins=ski=err=0; n=0
for line in open('/tmp/translations_data_v4.jsonl', encoding='utf-8'):
    line=line.strip()
    if not line: continue
    s,t = json.loads(line)
    try:
        r=cur.execute(sql,(s,t,s))
        if r: ins+=1
        else: ski+=1
    except Exception as e:
        err+=1
    n+=1
    if n%500==0: conn.commit()
conn.commit(); cur.close(); conn.close()
print(f'FILL total={n} inserted={ins} skipped={ski} errors={err}')
PYEOF

echo "[4.6/8] 清理 tabTranslation 重复行 (保留非空翻译, 每组仅留一行)..."
docker-compose -p erpnext exec -T db bash -c "mariadb -uroot -perpnext2026 localhost" <<'SQL'
UPDATE tabTranslation t
JOIN (SELECT language, source_text,
        (SELECT translated_text FROM tabTranslation t2
         WHERE t2.language=tt.language AND t2.source_text=tt.source_text AND t2.translated_text<>''
         ORDER BY LENGTH(t2.translated_text) DESC LIMIT 1) AS best
      FROM (SELECT DISTINCT language, source_text FROM tabTranslation) tt) b
  ON t.language=b.language AND t.source_text=b.source_text
SET t.translated_text=b.best
WHERE t.translated_text='' AND b.best IS NOT NULL;
DELETE FROM tabTranslation
WHERE name NOT IN (SELECT name FROM (SELECT MIN(name) AS name FROM tabTranslation GROUP BY language, source_text) k);
SQL

echo "[5/8] 确保系统语言为简体中文 (zh)..."
docker-compose -p erpnext exec -T backend bash -c "cd /home/frappe/frappe-bench && bench --site localhost console" <<'PYEOF'
import frappe
ss = frappe.get_doc('System Settings')
if ss.language != 'zh':
    ss.language = 'zh'
    ss.save()
frappe.db.set_value('User', 'Administrator', 'language', 'zh')
frappe.db.set_value('User', 'marvin.yen@apexichips.com', 'language', 'zh')
frappe.db.commit()
print('语言已设为 zh')
PYEOF

echo "[6/8] ★ 全面修复 System Manager 权限 (DocType/Workspace/Report/Page 全覆盖，并清理非法记录)..."
docker cp "$DIR/fix_perms_full.sql" erpnext-db-1:/tmp/fix_perms_full.sql
docker-compose -p erpnext exec -T db bash -c "mariadb -uroot -perpnext2026 localhost < /tmp/fix_perms_full.sql"

echo "[6.5/8] ★★★ 修复 Report 权限根因：给 tabHas Role 补 System Manager..."
# Report.is_permitted() 走的是 tabHas Role（不是 tabDocPerm）！
docker-compose -p erpnext exec -T db bash -c "mariadb -uroot -perpnext2026 localhost" <<'SQL'
INSERT INTO `tabHas Role` (name, creation, modified, modified_by, owner, docstatus,
    parent, parentfield, parenttype, idx, role)
SELECT 
    UUID(),
    NOW(), NOW(), 'Administrator', 'Administrator', 0,
    parent, 'roles', 'Report',
    (SELECT COALESCE(MAX(idx), 0) + 1 FROM `tabHas Role` hr2 WHERE hr2.parent = hr.parent),
    'System Manager'
FROM `tabHas Role` hr
WHERE parenttype = 'Report'
  AND parent IN (SELECT name FROM tabReport WHERE disabled=0)
  AND parent NOT IN (
      SELECT parent FROM `tabHas Role`
      WHERE parenttype='Report' AND role='System Manager'
  );
SQL

echo "[7/8] 清除缓存 + 重建搜索索引..."
docker-compose -p erpnext exec -T backend bench --site localhost clear-cache
docker-compose -p erpnext exec -T backend bench --site localhost build-search-index 2>/dev/null || true

echo "[8/8] 重启 backend / frontend..."
docker-compose -p erpnext restart backend frontend

echo ""
echo "========================================"
echo "完成！共导入 $total 条中文翻译到数据库"
echo "请强制刷新浏览器 (Cmd+Shift+R) 并重新登录"
echo "========================================"
