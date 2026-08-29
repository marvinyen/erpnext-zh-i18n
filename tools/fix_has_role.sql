-- 用 UUID 避免主键冲突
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

-- 验证这4个报错 Report
SELECT 'FIXED_4REPORTS' s, parent, role FROM `tabHas Role`
WHERE parent IN ('Purchase Order Trends', 'Sales Order Trends', 'Quality Inspection Summary', 'Project Summary')
AND parenttype = 'Report'
ORDER BY parent, role;

-- 统计还缺多少
SELECT 'STILL_MISSING_SM' s, COUNT(DISTINCT parent) c FROM `tabHas Role` hr
WHERE parenttype = 'Report'
  AND parent IN (SELECT name FROM tabReport WHERE disabled=0)
  AND parent NOT IN (
      SELECT parent FROM `tabHas Role` 
      WHERE parenttype='Report' AND role='System Manager'
  );

-- 总共插入了多少条
SELECT 'ROWS_INSERTED' s, ROW_COUNT() c;
