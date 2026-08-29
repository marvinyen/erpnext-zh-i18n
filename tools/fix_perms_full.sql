-- ============================================================
-- 彻底修复 System Manager 全量权限（DocType/Workspace/Report/Page）
-- 并清理 335 条非法 parenttype='DocPerm' 孤儿记录
-- ============================================================

-- 0. 删除非法孤儿记录（parenttype 值非法，Frappe 会忽略，等于废数据）
DELETE FROM tabDocPerm WHERE parenttype='DocPerm';
SELECT 'AFTER_DELETE_ORPHANS' AS step, ROW_COUNT() AS removed;

-- 通用字段列表（不含 match，使用默认 NULL）
-- name,creation,modified,modified_by,owner,docstatus,parent,parentfield,parenttype,idx,permlevel,role,
--   read,write,create,submit,cancel,delete,amend,report,export,import,share,print,email,if_owner,select,mask,impersonate

-- 1. DocType（仅非子表，排除 old/custom 临时表）
INSERT INTO tabDocPerm
  (name,creation,modified,modified_by,owner,docstatus,parent,parentfield,parenttype,idx,permlevel,role,
   `read`,`write`,`create`,`submit`,`cancel`,`delete`,`amend`,`report`,`export`,`import`,`share`,`print`,`email`,if_owner,`select`,`mask`,impersonate)
SELECT UUID(), NOW(), NOW(), 'Administrator','Administrator',0, t.name,'permissions','DocType',1,0,'System Manager',
       1,1,1,0,0,1,0,1,1,0,1,1,1,0,0,0,0
FROM tabDocType t
LEFT JOIN tabDocPerm dp ON dp.parent=t.name AND dp.role='System Manager' AND dp.parentfield='permissions' AND dp.parenttype='DocType'
WHERE dp.name IS NULL AND t.istable=0 AND t.name NOT LIKE '%old' AND t.name NOT LIKE '%custom';
SELECT 'DOCTYPE_INSERTED' AS step, ROW_COUNT() AS added;

-- 2. Workspace
INSERT INTO tabDocPerm
  (name,creation,modified,modified_by,owner,docstatus,parent,parentfield,parenttype,idx,permlevel,role,
   `read`,`write`,`create`,`submit`,`cancel`,`delete`,`amend`,`report`,`export`,`import`,`share`,`print`,`email`,if_owner,`select`,`mask`,impersonate)
SELECT UUID(), NOW(), NOW(), 'Administrator','Administrator',0, t.name,'permissions','Workspace',1,0,'System Manager',
       1,1,1,0,0,1,0,1,1,0,1,1,1,0,0,0,0
FROM tabWorkspace t
LEFT JOIN tabDocPerm dp ON dp.parent=t.name AND dp.role='System Manager' AND dp.parentfield='permissions' AND dp.parenttype='Workspace'
WHERE dp.name IS NULL;
SELECT 'WORKSPACE_INSERTED' AS step, ROW_COUNT() AS added;

-- 3. Report
INSERT INTO tabDocPerm
  (name,creation,modified,modified_by,owner,docstatus,parent,parentfield,parenttype,idx,permlevel,role,
   `read`,`write`,`create`,`submit`,`cancel`,`delete`,`amend`,`report`,`export`,`import`,`share`,`print`,`email`,if_owner,`select`,`mask`,impersonate)
SELECT UUID(), NOW(), NOW(), 'Administrator','Administrator',0, t.name,'permissions','Report',1,0,'System Manager',
       1,1,1,0,0,1,0,1,1,0,1,1,1,0,0,0,0
FROM tabReport t
LEFT JOIN tabDocPerm dp ON dp.parent=t.name AND dp.role='System Manager' AND dp.parentfield='permissions' AND dp.parenttype='Report'
WHERE dp.name IS NULL;
SELECT 'REPORT_INSERTED' AS step, ROW_COUNT() AS added;

-- 4. Page
INSERT INTO tabDocPerm
  (name,creation,modified,modified_by,owner,docstatus,parent,parentfield,parenttype,idx,permlevel,role,
   `read`,`write`,`create`,`submit`,`cancel`,`delete`,`amend`,`report`,`export`,`import`,`share`,`print`,`email`,if_owner,`select`,`mask`,impersonate)
SELECT UUID(), NOW(), NOW(), 'Administrator','Administrator',0, t.name,'permissions','Page',1,0,'System Manager',
       1,1,1,0,0,1,0,1,1,0,1,1,1,0,0,0,0
FROM tabPage t
LEFT JOIN tabDocPerm dp ON dp.parent=t.name AND dp.role='System Manager' AND dp.parentfield='permissions' AND dp.parenttype='Page'
WHERE dp.name IS NULL;
SELECT 'PAGE_INSERTED' AS step, ROW_COUNT() AS added;

-- 5. 去重：同一 (parent, role, parenttype, parentfield) 仅保留一条
DELETE dp1 FROM tabDocPerm dp1
INNER JOIN tabDocPerm dp2
  ON dp1.parent=dp2.parent AND dp1.role=dp2.role AND dp1.parenttype=dp2.parenttype AND dp1.parentfield=dp2.parentfield
WHERE dp1.name > dp2.name AND dp1.role='System Manager';
SELECT 'DEDUP_REMOVED' AS step, ROW_COUNT() AS removed;

-- 6. 修复后统计
SELECT 'FINAL_PERMS_BY_PARENTTYPE' AS step, IFNULL(parenttype,'NULL') AS parenttype, COUNT(*) AS cnt
FROM tabDocPerm WHERE role='System Manager' GROUP BY parenttype;

SELECT 'FINAL_BROKEN_NULL' AS step, COUNT(*) AS cnt FROM tabDocPerm
WHERE parentfield IS NULL OR parentfield='' OR parenttype IS NULL OR parenttype='';
