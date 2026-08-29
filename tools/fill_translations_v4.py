#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ERPNext 深度翻译填充工具 v4 (大幅扩充词表 + 递归组合 + 回写 .po)
- 大幅扩充 TERM_MAP 专业词表 (ERPNEXT/FRAPPE 领域词汇)
- 递归组合翻译: 前缀动词(Create/View/...) + 后缀名词(...Trends/...Summary/...)
- 就地填充 .po 空 msgstr (只填空的, 不覆盖已有翻译)
- 输出 JSONL 供参数化导入 tabTranslation (NOT EXISTS 防重复)
"""
import polib
import os
import re
import json

# ======================================================================
# 专业词表 (英文 -> 简体中文)
# 力求覆盖 ERPNext / Frappe 各模块高频 DocType、字段、动作、状态、单位
# ======================================================================
TERM_MAP = {
    # ---- 最高频 UI ----
    'Notification': '通知', 'Notifications': '通知', 'Notification Settings': '通知设置',
    'List View': '列表视图', 'Saved Filters': '已保存筛选', 'Skip All': '全部跳过',
    'Getting Started': '入门指南', 'Your Shortcuts': '快捷方式',
    'Reports & Masters': '报表与主数据', 'Last Year': '去年',
    'Last synced': '最后同步', '0% completed': '0% 完成',
    "You haven't created": '您尚未创建', 'Create your first': '创建您的第一个',
    'yet': '', 'Filters': '筛选器', 'Created': '创建于', 'Modified': '修改于',
    'ID': '编号', 'Date': '日期', 'Name': '名称', 'Type': '类型',
    'Status': '状态', 'Description': '描述', 'Company': '公司',
    'Customer': '客户', 'Supplier': '供应商', 'Item': '物料', 'Items': '物料',
    'User': '用户', 'Role': '角色', 'Email': '邮箱', 'Phone': '电话',
    'Address': '地址', 'Amount': '金额', 'Total': '合计', 'Quantity': '数量',
    'Rate': '单价', 'Price': '价格', 'Warehouse': '仓库', 'Account': '科目',
    'Tax': '税', 'Discount': '折扣', 'Settings': '设置', 'Setup': '设置',
    'Create': '新建', 'Save': '保存', 'Delete': '删除', 'Cancel': '取消',
    'Submit': '提交', 'Update': '更新', 'Edit': '编辑', 'View': '查看',
    'Search': '搜索', 'Print': '打印', 'Export': '导出', 'Import': '导入',
    'Home': '首页', 'Dashboard': '仪表板', 'Module': '模块', 'Menu': '菜单',
    'New': '新建', 'Add': '添加', 'Open': '打开', 'Close': '关闭',
    'Approve': '审批', 'Reject': '拒绝', 'Enable': '启用', 'Disable': '禁用',
    'Select': '选择', 'Generate': '生成', 'Configure': '配置', 'Review': '检查',
    'Make': '创建', 'Copy': '复制', 'Refresh': '刷新', 'Reset': '重置',
    'Confirm': '确认', 'Merge': '合并', 'Split': '拆分', 'Assign': '分配',
    'Attach': '附件', 'Download': '下载', 'Upload': '上传', 'Send': '发送',
    'Send Email': '发送邮件', 'Reply': '回复', 'Forward': '转发',
    'Comment': '备注', 'Like': '赞', 'Share': '分享', 'Follow': '关注',
    'Unfollow': '取消关注', 'Print Format': '打印格式', 'Print Style': '打印样式',
    'Email Template': '邮件模板', 'Email Digest': '邮件摘要',
    'Email Account': '邮件账户', 'Email Domain': '邮件域', 'Email Group': '邮件组',
    'Email Rule': '邮件规则', 'Email Queue': '邮件队列', 'Email Unsubscribe': '邮件退订',

    # ---- 通用名词 ----
    'Order': '订单', 'Orders': '订单', 'Invoice': '发票', 'Invoices': '发票',
    'Quotation': '报价单', 'Quotations': '报价单', 'Quote': '报价', 'Quotes': '报价',
    'Delivery': '送货', 'Receipt': '收据', 'Receipts': '收据', 'Note': '单', 'Notes': '单',
    'Entry': '分录', 'Entries': '分录', 'Product': '产品', 'Products': '产品',
    'Customer': '客户', 'Customers': '客户', 'Supplier': '供应商', 'Suppliers': '供应商',
    'Warehouse': '仓库', 'Warehouses': '仓库', 'Account': '科目', 'Accounts': '科目',
    'Journal': '日记账', 'Payment': '付款', 'Payments': '付款', 'Tax': '税', 'Taxes': '税',
    'Discount': '折扣', 'Quantity': '数量', 'Rate': '费率', 'Amount': '金额',
    'Total': '合计', 'Subtotal': '小计', 'Balance': '余额', 'Balance Sheet': '资产负债表',
    'Description': '描述', 'Name': '名称', 'Title': '标题', 'Remark': '备注',
    'Remarks': '备注', 'Note': '备注', 'Notes': '备注', 'Comment': '备注',
    'User': '用户', 'Users': '用户', 'Role': '角色', 'Roles': '角色',
    'Permission': '权限', 'Permissions': '权限', 'Company': '公司', 'Companies': '公司',
    'Branch': '分支机构', 'Project': '项目', 'Projects': '项目', 'Task': '任务',
    'Tasks': '任务', 'Employee': '员工', 'Employees': '员工', 'Department': '部门',
    'Departments': '部门', 'Lead': '线索', 'Leads': '线索', 'Opportunity': '商机',
    'Opportunities': '商机', 'Campaign': '活动', 'Campaigns': '活动', 'Issue': '问题',
    'Issues': '问题', 'Ticket': '工单', 'Tickets': '工单', 'Asset': '资产',
    'Assets': '资产', 'Material': '物料', 'BOM': '物料清单', 'Routing': '工艺路线',
    'Operation': '工序', 'Operations': '工序', 'Stock': '库存', 'Purchase': '采购',
    'Sales': '销售', 'Manufacturing': '制造', 'Report': '报表', 'Reports': '报表',
    'Summary': '汇总', 'Trend': '趋势', 'Trends': '趋势', 'Setup': '设置',
    'Settings': '设置', 'List': '列表', 'Detail': '明细', 'Details': '明细',
    'Dashboard': '仪表板', 'Master': '主数据', 'Template': '模板', 'Templates': '模板',
    'Group': '组', 'Groups': '组', 'Category': '类别', 'Categories': '类别',
    'Type': '类型', 'Types': '类型', 'Status': '状态', 'Date': '日期',
    'Time': '时间', 'Location': '位置', 'Region': '地区', 'Country': '国家',
    'City': '城市', 'State': '省/州', 'Currency': '币种', 'UOM': '计量单位',
    'Unit of Measure': '计量单位', 'Serial No': '序列号', 'Serial No.': '序列号',
    'Serial Number': '序列号', 'Batch': '批次', 'Bin': '库位', 'Contact': '联系人',
    'Contacts': '联系人', 'Address': '地址', 'Phone': '电话', 'Mobile': '手机',
    'Fax': '传真', 'Website': '网站', 'Web Page': '网页', 'Web Pages': '网页',
    'Blog': '博客', 'Blog Post': '博客文章', 'Newsletter': '邮件', 'Forum': '论坛',
    'Discussion': '讨论', 'Event': '事件', 'To Do': '待办', 'To Dos': '待办',
    'File': '文件', 'Files': '文件', 'Folder': '文件夹', 'Document': '文档',
    'Documents': '文档', 'Attachment': '附件', 'Image': '图片', 'Images': '图片',
    'Page': '页面', 'Pages': '页面', 'Workspace': '工作区', 'DocType': '文档类型',
    'Field': '字段', 'Fields': '字段', 'Form': '表单', 'Forms': '表单',
    'Workflow': '工作流', 'Workflow Action': '工作流动作', 'Workflow State': '工作流状态',
    'Auto Repeat': '自动重复', 'Scheduler': '调度器', 'Background Job': '后台任务',
    'Error Log': '错误日志', 'Activity Log': '活动日志', 'Audit Trail': '审计追踪',
    'Integration': '集成', 'Webhook': '网络钩子', 'OAuth': '授权', 'API': '接口',
    'Social Login': '社交登录', 'System Settings': '系统设置', 'User Settings': '用户设置',
    'Role Permissions': '角色权限', 'Custom Field': '自定义字段',
    'Custom Script': '自定义脚本', 'Customize Form': '自定义表单',
    'Web Form': '网络表单', 'Print Format': '打印格式', 'Email Template': '邮件模板',

    # ---- 销售模块 ----
    'Selling Setup': '销售设置', 'Sales Order': '销售订单', 'Sales Orders': '销售订单',
    'Sales Invoice': '销售发票', 'Sales Invoices': '销售发票',
    'Sales Invoice Item': '销售发票物料', 'Sales Order Item': '销售订单物料',
    'Quotation': '报价单', 'Quotation Item': '报价单物料', 'Delivery Note': '送货单',
    'Delivery Note Item': '送货单物料', 'Customer Group': '客户组', 'Territory': '地区',
    'Sales Person': '销售人员', 'Sales Persons': '销售人员', 'Sales Partner': '销售伙伴',
    'Sales Team': '销售团队', 'Sales Taxes and Charges': '销售税费',
    'Sales Taxes and Charges Template': '销售税费模板', 'POS': 'POS', 'POS Profile': 'POS 配置',
    'POS Invoice': 'POS 发票', 'POS Settings': 'POS 设置', 'Customer Credit Limit': '客户信用额度',
    'Sales Order Trends': '销售订单趋势', 'Sales Invoice Trends': '销售发票趋势',
    'Quotation Trends': '报价单趋势', 'Sales Trends': '销售趋势',
    'Sales Register': '销售登记', 'Sales Partner Commission': '销售伙伴佣金',
    'Customer Acquisition': '客户获取', 'Sales Pipeline': '销售管道',
    'Create Customer': '新建客户', 'Create Sales Invoice': '新建销售发票',
    'Create Sales Order': '新建销售订单', 'View Sales Order Analysis': '查看销售订单分析',
    'Review Selling Settings': '检查销售设置', 'Selling': '销售',

    # ---- 采购模块 ----
    'Buying Setup': '采购设置', 'Purchase Order': '采购订单', 'Purchase Orders': '采购订单',
    'Purchase Order Item': '采购订单物料', 'Purchase Invoice': '采购发票',
    'Purchase Invoice Item': '采购发票物料', 'Purchase Receipt': '采购收货',
    'Purchase Receipt Item': '采购收货物料', 'Supplier Quotation': '供应商报价',
    'Supplier Quotation Item': '供应商报价物料', 'Supplier Group': '供应商组',
    'Supplier Scorecard': '供应商记分卡', 'Supplier Scorecard Variable': '供应商记分卡变量',
    'Supplier Scorecard Scoring Variable': '供应商记分卡评分变量',
    'Request for Quotation': '询价单', 'Request for Quotation Item': '询价单物料',
    'Material Request': '物料申请', 'Material Request Item': '物料申请物料',
    'Purchase Taxes and Charges': '采购税费', 'Purchase Taxes and Charges Template': '采购税费模板',
    'Subcontracting': '委外', 'Subcontracting Order': '委外订单',
    'Subcontracting Receipt': '委外收货', 'Subcontracting Order Item': '委外订单物料',
    'Create supplier': '新建供应商', 'Create Purchase Invoice': '新建采购发票',
    'Create Purchase Order': '新建采购订单', 'View Purchase Order Analysis': '查看采购订单分析',
    'Review Buying Settings': '检查采购设置', 'Buying': '采购',
    'Purchase Order Trends': '采购订单趋势', 'Purchase Receipt Trends': '采购收货趋势',
    'Purchase Invoice Trends': '采购发票趋势', 'Purchase Trends': '采购趋势',
    'Supplier Quotation Trends': '供应商报价趋势',

    # ---- 库存模块 ----
    'Stock Entry': '库存分录', 'Stock Entry Detail': '库存分录明细', 'Stock Balance': '库存余额',
    'Stock Ledger': '库存分类账', 'Stock Ledger Entry': '库存分类账分录',
    'Stock Reconciliation': '库存盘点', 'Stock Reconciliation Item': '库存盘点物料',
    'Material Request': '物料申请', 'Item Group': '物料组', 'Item Groups': '物料组',
    'Item Price': '物料价格', 'Item Prices': '物料价格', 'Price List': '价格表',
    'Price Lists': '价格表', 'Price List Country': '价格表国家',
    'Batch': '批次', 'Serial No': '序列号', 'Bin': '库位', 'Warehouse': '仓库',
    'Warehouse Type': '仓库类型', 'Warehouse Type Details': '仓库类型明细',
    'Stock Settings': '库存设置', 'Stock Report': '库存报表', 'Available Stock': '可用库存',
    'Stock Level': '库存水平', 'Stock Ageing': '库存账龄', 'Stock Ageing Report': '库存账龄报表',
    'Stock Analytics': '库存分析', 'Stock Balance Report': '库存余额报表',
    'Stock Summary': '库存汇总', 'Stock Projected Quantity': '库存预计数量',
    'Landed Cost Voucher': '落地成本凭证', 'Landed Cost Item': '落地成本物料',
    'Landed Cost Taxes and Charges': '落地成本税费', 'Packed Item': '打包物料',
    'Delivery Note': '送货单', 'Delivery Trip': '配送行程', 'Delivery Settings': '配送设置',
    'Putaway Rule': '上架规则', 'Item Variant': '物料变体', 'Item Variant Settings': '物料变体设置',
    'Item Attribute': '物料属性', 'Item Attribute Value': '物料属性值',
    'Item Classification': '物料分类', 'Item Default': '物料默认值',
    'Item Reorder': '物料补货', 'Item Source': '物料来源', 'Item Tax': '物料税',
    'Item Customer Detail': '物料客户明细', 'Item Supplier': '物料供应商',
    'Item Alternative': '物料替代', 'UOM Conversion Detail': '计量单位换算明细',
    'UOM Category': '计量单位类别', 'Opening Stock': '期初库存', 'Closing Stock': '期末库存',
    'Stock Opening': '库存期初', 'Repost Item Valuation': '重算物料估值',
    'Quality Inspection': '质量检验', 'Quality Inspection Template': '质量检验模板',
    'Quality Inspection Reading': '质量检验读数', 'Quality Goal': '质量目标',
    'Quality Meeting': '质量会议', 'Quality Meeting Minutes': '质量会议纪要',
    'Quality Action': '质量措施', 'Quality Feedback': '质量反馈', 'Quality Procedure': '质量程序',
    'Quality Review': '质量评审', 'Quality Issue': '质量问题', 'Quality Issue List': '质量问题清单',

    # ---- 制造模块 ----
    'Manufacturing Setup': '制造设置', 'Work Order': '工作指示', 'Work Orders': '工作指示',
    'Work Order Item': '工作指示物料', 'Production Plan': '生产计划',
    'Production Plan Item': '生产计划物料', 'Production Plan Sales Order': '生产计划销售订单',
    'Production Plan Material Request': '生产计划物料申请', 'BOM': '物料清单',
    'BOM Item': '物料清单物料', 'BOM Operation': '物料清单工序', 'BOM Scrap Item': '物料清单废料',
    'BOM Explosion Item': '物料清单展开物料', 'Operation': '工序', 'Workstation': '工作站',
    'Workstation Type': '工作站类型', 'Job Card': '作业卡', 'Job Card Item': '作业卡物料',
    'Job Card Operation': '作业卡工序', 'Operation Cost': '工序成本',
    'Routing': '工艺路线', 'Routing Operation': '工艺路线工序',
    'Quality Inspection': '质量检验', 'Raw Material': '原材料', 'Finished Good': '成品',
    'Finished Goods': '成品', 'Scrap': '废料', 'WIP Work Orders': '在制工单',
    'Create Raw Material': '新建原材料', 'Create Finished Good': '新建成品',
    'Create Operation': '新建工序', 'Create Bill of Materials': '新建物料清单',
    'Create Work Order': '新建工作指示', 'View Work Order Summary': '查看工作指示汇总',
    'Review Manufacturing Settings': '检查制造设置', 'Manufacturing': '制造',
    'Timesheet': '工时表', 'Timesheet Detail': '工时表明细', 'Downtime Entry': '停机记录',
    'Downtime Reason': '停机原因', 'Work Order Summary': '工作指示汇总',
    'Work Order Trends': '工作指示趋势', 'Production Analytics': '生产分析',
    'Manufacturing Analytics': '制造分析', 'Production Plan Summary': '生产计划汇总',
    'BOM Comparison': '物料清单对比', 'BOM Update Tool': '物料清单更新工具',
    'BOM Cost': '物料清单成本', 'Work Instruction': '作业指示',
    'Job Card Time Log': '作业卡时间日志', 'Employee Advanced Salary': '员工预支薪资',

    # ---- 财务模块 ----
    'Trial Balance': '试算表', 'Balance Sheet': '资产负债表',
    'Profit and Loss': '损益表', 'Accounts Payable': '应付账款',
    'Accounts Receivable': '应收账款', 'Payment Entry': '付款分录',
    'Payment Entry Reference': '付款分录引用', 'Journal Entry': '日记账分录',
    'Journal Entry Account': '日记账分录科目', 'Fiscal Year': '财年',
    'Fiscal Years': '财年', 'Budget': '预算', 'Budget Account': '预算科目',
    'Expense Claim': '费用报销', 'Expense Claim Detail': '费用报销明细',
    'Cost Center': '成本中心', 'Cost Center Allocation': '成本中心分配',
    'Accounts Payable Summary': '应付账款汇总', 'Accounts Receivable Summary': '应收账款汇总',
    'Bank Clearance Summary': '银行清算汇总', 'Bank Reconciliation': '银行对账',
    'Bank Reconciliation Statement': '银行对账清单', 'Bank Account': '银行账户',
    'Bank Accounts': '银行账户', 'Bank Guarantee': '银行保函', 'Bank Transaction': '银行交易',
    'Bank Statement': '银行对账单', 'Tax Category': '税类别', 'Tax Rule': '税规则',
    'Tax Withholding Category': '税预扣类别', 'Taxable Account': '应税科目',
    'Pricing Rule': '定价规则', 'Pricing Rule Item Group': '定价规则物料组',
    'Pricing Rule Item Code': '定价规则物料代码', 'Discount': '折扣',
    'Loyalty Program': '会员积分计划', 'Loyalty Point Entry': '会员积分分录',
    'GL Entry': '总账分录', 'GL Entry Detail': '总账分录明细', 'GL Balance': '总账余额',
    'Period Closing Voucher': '期间结账凭证', 'Period Closing': '期间结账',
    'Asset': '资产', 'Asset Category': '资产类别', 'Asset Location': '资产位置',
    'Asset Value Adjustment': '资产价值调整', 'Asset Depreciation Schedule': '资产折旧计划',
    'Asset Movement': '资产移动', 'Asset Repair': '资产维修', 'Asset Capitalization': '资产资本化',
    'Asset Disposal': '资产处置', 'Asset Depreciation': '资产折旧',
    'Subscription': '订阅', 'Subscription Plan': '订阅计划', 'Subscription Invoice': '订阅发票',
    'Payment Gateway': '支付网关', 'Payment Request': '付款申请',
    'Payment Terms Template': '付款条款模板', 'Payment Schedule': '付款计划',
    'Payment Order': '付款指令', 'Payment Ledger': '付款分类账',
    'Currency Exchange': '币种兑换', 'Currency Exchange Settings': '币种兑换设置',
    'Exchange Rate': '汇率', 'Multi Currency': '多币种', 'Loan': '贷款',
    'Loan Application': '贷款申请', 'Loan Repayment': '贷款还款', 'Loan disbursement': '贷款发放',
    'Process Loan Interest Accrual': '处理贷款利息计提', 'Salary Slip': '工资单',
    'Salary Slip Loan': '工资单贷款', 'Salary Component': '工资组成',
    'Salary Structure': '薪资结构', 'Salary Structure Assignment': '薪资结构分配',
    'Income Tax Slab': '所得税级距', 'Payroll Entry': '工资单分录', 'Payroll Period': '工资周期',
    'Employee Tax Exemption': '员工免税', 'Provident Fund': '公积金', 'Gratuity': '离职金',
    'Bank Clearance': '银行清算', 'Cheque': '支票', 'Cheque Print Template': '支票打印模板',
    'Mode of Payment': '付款方式', 'Mode of Payment Account': '付款方式科目',
    'Account Type': '科目类型', 'Account Group': '科目组', 'Root Type': '根类型',
    'Account Balance': '科目余额', 'Account Head': '科目', 'Account Dimension': '科目维度',
    'Accounting Dimension': '会计维度', 'Accounting Period': '会计期间',
    'Accounting Settings': '会计设置', 'Chart of Accounts': '科目表',
    'Chart of Accounts Importer': '科目表导入器', 'Capital Account': '资本科目',
    'Expense Account': '费用科目', 'Income Account': '收入科目',
    'Tax Account': '税科目', 'Bank Account': '银行账户', 'Cash Account': '现金科目',
    'Receivable Account': '应收科目', 'Payable Account': '应付科目',
    'Stock Account': '库存科目', 'Cost of Goods Sold': '销货成本',
    'Fixed Asset Account': '固定资产科目', 'Accumulated Depreciation': '累计折旧',
    'Depreciation Account': '折旧科目', 'Disposal Account': '处置科目',
    'Difference Account': '差异科目', 'Round Off Account': '舍入科目',
    'Suspense Account': '暂记科目', 'Temporary Account': '临时科目',
    'Permanent Account': '永久科目', 'Planned Revenue': '计划收入',
    'Planned Expense': '计划费用', 'Budget Variance': '预算差异',

    # ---- 项目模块 ----
    'Project': '项目', 'Project Setup': '项目设置', 'Project Template': '项目模板',
    'Project Type': '项目类型', 'Project Update': '项目更新', 'Project Task': '项目任务',
    'Project User': '项目成员', 'Project Milestone': '项目里程碑',
    'Project Copy': '项目复制', 'Project Summary': '项目汇总', 'Project Analytics': '项目分析',
    'Project Profitability': '项目盈利分析', 'Project Billing': '项目计费',
    'Task': '任务', 'Task Dependencies': '任务依赖', 'Task Timer': '任务计时器',
    'Timesheet': '工时表', 'Timesheet Detail': '工时表明细',
    'Review Project Settings': '检查项目设置',

    # ---- HR 模块 ----
    'Employee': '员工', 'Employee Group': '员工组', 'Employee Grade': '员工等级',
    'Employee Category': '员工类别', 'Employee Checkin': '员工签到',
    'Employee Advance': '员工预支', 'Employee Incentive': '员工激励',
    'Employee Boosting': '员工提升', 'Employee Referral': '员工推荐',
    'Employee Tax Exemption Declaration': '员工免税申报',
    'Employee Tax Exemption Proof Submission': '员工免税证明提交',
    'Employee Education': '员工教育', 'Employee Experience': '员工经历',
    'Employee Emergency Contact': '员工紧急联系人', 'Employee Health Insurance': '员工健康保险',
    'Employee Internal Work History': '员工内部工作历史', 'Employee External Work History': '员工外部工作历史',
    'Employee Skill Map': '员工技能映射', 'Employee Skill': '员工技能',
    'Employee Attendance Tool': '员工考勤工具', 'Employee Loan': '员工贷款',
    'Department': '部门', 'Designation': '职位', 'Designation Skill': '职位技能',
    'Branch': '分支机构', 'Grade': '等级', 'Shift Type': '班次类型',
    'Shift Assignment': '班次分配', 'Shift Request': '班次申请',
    'Attendance': '考勤', 'Attendance Request': '考勤申请', 'Attendance Record': '考勤记录',
    'Leave Application': '请假申请', 'Leave Type': '请假类型', 'Leave Policy': '请假政策',
    'Leave Policy Assignment': '请假政策分配', 'Leave Allocation': '请假额度分配',
    'Leave Block List': '请假封锁清单', 'Leave Encashment': '请假兑现',
    'Leave Ledger Entry': '请假分类账分录', 'Compensatory Leave Request': '补休申请',
    'Holiday List': '假日清单', 'Holiday': '假日', 'Salary Slip': '工资单',
    'Salary Component': '工资组成', 'Salary Structure': '薪资结构',
    'Salary Structure Assignment': '薪资结构分配', 'Salary Detail': '薪资明细',
    'Salary Rule': '薪资规则', 'Payroll Entry': '工资分录', 'Payroll Period': '工资周期',
    'Payroll Period Date': '工资周期日期', 'Income Tax Slab': '所得税级距',
    'Income Tax Computation': '所得税计算', 'Provident Fund': '公积金',
    'Gratuity': '离职金', 'Employee Benefit Application': '员工福利申请',
    'Employee Benefit Claim': '员工福利申领', 'Employee Benefit Type': '员工福利类型',
    'HR Settings': '人力资源设置', 'HR Setup': '人力资源设置',
    'Recruitment': '招聘', 'Job Applicant': '应聘者', 'Job Opening': '招聘职位',
    'Job Offer': '录用通知', 'Job Offer Term': '录用条款', 'Interview': '面试',
    'Interview Round': '面试轮次', 'Interview Feedback': '面试反馈',
    'Interview Type': '面试类型', 'Skill Assessment': '技能评估',
    'Appraisal': '考核', 'Appraisal Template': '考核模板', 'Appraisal Cycle': '考核周期',
    'Training Program': '培训计划', 'Training Event': '培训事件', 'Training Result': '培训结果',
    'Training Feedback': '培训反馈', 'Course': '课程', 'Course Enrollment': '课程报名',
    'Course Schedule': '课程安排', 'Student': '学生', 'Student Group': '学生组',
    'Student Batch': '学生批次', 'Instructor': '讲师', 'Program': '培养方案',
    'Program Enrollment': '培养方案报名', 'Fees': '费用', 'Fee Structure': '费用结构',
    'Examination': '考试', 'Assessment Plan': '评估计划', 'Guardian': '监护人',

    # ---- 网站/CRM 模块 ----
    'CRM Settings': 'CRM 设置', 'Lead': '线索', 'Opportunity': '商机',
    'Prospect': '潜在客户', 'Prospect List': '潜在客户清单', 'Call Log': '通话记录',
    'Meeting': '会议', 'To Do': '待办', 'Note': '备注', 'Campaign': '活动',
    'Campaign Email Schedule': '活动邮件计划', 'Email Campaign': '邮件活动',
    'Web Page': '网页', 'Website': '网站', 'Website Settings': '网站设置',
    'Website Theme': '网站主题', 'Website Slideshow': '网站幻灯片',
    'Website Route Meta': '网站路由元信息', 'Website Meta Tag': '网站元标签',
    'Website Analytics': '网站分析', 'Blog Post': '博客文章', 'Blog Category': '博客类别',
    'Blog Settings': '博客设置', 'Newsletter': '邮件', 'Newsletter List': '邮件清单',
    'Email Group': '邮件组', 'Email Campaign': '邮件活动', 'Forum': '论坛',
    'Forum Profile': '论坛资料', 'Forum Post': '论坛帖子', 'Forum Settings': '论坛设置',
    'Discussion': '讨论', 'Discussion Topic': '讨论主题', 'Comment': '评论',
    'Help Article': '帮助文章', 'Help Category': '帮助类别', 'Support Ticket': '支持工单',
    'Support Settings': '支持设置', 'Service Level Agreement': '服务级别协议',
    'SLA Document': 'SLA 文档', 'SLA Fulfilled On': 'SLA 达成于',
    'SLA Failed On': 'SLA 未达成于', 'Service Day': '服务日', 'Holiday List': '假日清单',
    'Issue': '问题', 'Issue Type': '问题类型', 'Issue Priority': '问题优先级',
    'Maintenance': '维护', 'Maintenance Schedule': '维护计划', 'Maintenance Visit': '维护拜访',
    'Maintenance Team': '维护团队', 'Warranty': '保修', 'Warranty Claim': '保修申请',
    'Warranty Claim Item': '保修申请物料', 'Service Request': '服务申请',
    'Onboarding': '入职引导', 'Onboarding Step': '入职引导步骤', 'Onboarding Template': '入职模板',
    'UI Tour': '界面导览', 'Walkthrough': '导览', 'Step': '步骤',

    # ---- 资产/质量/教育等 ----
    'Asset Setup': '资产设置', 'Asset Category': '资产类别', 'Asset Location': '资产位置',
    'Asset Capitalization': '资产资本化', 'Asset Disposal': '资产处置',
    'Asset Depreciation Schedule': '资产折旧计划', 'Asset Movement': '资产移动',
    'Asset Repair': '资产维修', 'Asset Value Adjustment': '资产价值调整',
    'Asset Maintenance': '资产维护', 'Asset Maintenance Log': '资产维护日志',
    'Asset Maintenance Team': '资产维护团队', 'Asset Finance Book': '资产财务账簿',
    'Linked Invoice': '关联发票', 'Linked Purchase Invoice': '关联采购发票',
    'Linked Sales Invoice': '关联销售发票', 'Linked Delivery Note': '关联送货单',
    'Linked Purchase Receipt': '关联采购收货', 'Linked Material Request': '关联物料申请',
    'Quality Setup': '质量设置', 'Quality Action': '质量措施', 'Quality Feedback': '质量反馈',
    'Quality Meeting': '质量会议', 'Quality Goal': '质量目标', 'Quality Issue': '质量问题',
    'Quality Procedure': '质量程序', 'Quality Review': '质量评审', 'Quality Procedure': '质量程序',
    'Education': '教育', 'Education Settings': '教育设置', 'Student': '学生',
    'Student Group': '学生组', 'Course': '课程', 'Program': '培养方案',

    # ---- 状态值 ----
    'Draft': '草稿', 'Submitted': '已提交', 'Cancelled': '已取消',
    'Approved': '已批准', 'Rejected': '已拒绝', 'Closed': '已关闭',
    'Completed': '已完成', 'Pending': '待处理', 'Active': '有效',
    'Inactive': '无效', 'Disabled': '已禁用', 'Enabled': '已启用',
    'Open': '打开', 'Opened': '已打开', 'Resolved': '已解决',
    'Reopened': '重新打开', 'Working': '进行中', 'On Hold': '暂停',
    'Stopped': '已停止', 'Running': '运行中', 'Queued': '排队中',
    'Success': '成功', 'Failed': '失败', 'Skipped': '已跳过',
    'Paid': '已付款', 'Unpaid': '未付款', 'Partially Paid': '部分付款',
    'Overdue': '逾期', 'Due': '到期', 'Delivered': '已交付',
    'Not Delivered': '未交付', 'Received': '已收货', 'Not Received': '未收货',
    'Manufactured': '已制造', 'Not Manufactured': '未制造', 'Consumed': '已消耗',
    'Returned': '已退回', 'To Bill': '待开票', 'To Receive': '待收货',
    'To Deliver': '待交付', 'To Produce': '待生产', 'To Issue': '待发放',
    'To Receive and Bill': '待收货并开票', 'To Deliver and Bill': '待交付并开票',
    'Loading...': '加载中...', 'No data available': '暂无数据',
    'No records found': '未找到记录', 'Successfully': '成功',
    'Error': '错误', 'Warning': '警告', 'Info': '信息', 'Critical': '严重',
    'Completed successfully': '已完成', 'Saved successfully': '已保存',
    'Deleted successfully': '已删除', 'Updated successfully': '已更新',
    'Submitted successfully': '已提交', 'Cancelled successfully': '已取消',

    # ---- 单位 ----
    'Nos': '个', 'Set': '套', 'Piece': '件', 'Pieces': '件', 'Litre': '升',
    'Liters': '升', 'Kg': '千克', 'Kg(s)': '千克', 'Ton': '吨', 'Meter': '米',
    'Meters': '米', 'Hour': '小时', 'Hours': '小时', 'Day': '天', 'Days': '天',
    'Week': '周', 'Weeks': '周', 'Month': '月', 'Months': '月',
    'Year': '年', 'Years': '年', 'Minute': '分钟', 'Minutes': '分钟',
    'Second': '秒', 'Seconds': '秒', 'Box': '箱', 'Boxes': '箱', 'Pack': '包',
    'Pack(s)': '包', 'Roll': '卷', 'Carton': '纸箱', 'Pair': '对',
    'Dozen': '打', 'Gram': '克', 'Milligram': '毫克', 'Centimeter': '厘米',
    'Millimeter': '毫米', 'Kilometer': '千米', 'Square Meter': '平方米',

    # ---- 星期/月份 ----
    'Monday': '星期一', 'Tuesday': '星期二', 'Wednesday': '星期三',
    'Thursday': '星期四', 'Friday': '星期五', 'Saturday': '星期六',
    'Sunday': '星期日', 'January': '一月', 'February': '二月',
    'March': '三月', 'April': '四月', 'May': '五月', 'June': '六月',
    'July': '七月', 'August': '八月', 'September': '九月',
    'October': '十月', 'November': '十一月', 'December': '十二月',
    'Jan': '1月', 'Feb': '2月', 'Mar': '3月', 'Apr': '4月', 'Jun': '6月',
    'Jul': '7月', 'Aug': '8月', 'Sep': '9月', 'Oct': '10月', 'Nov': '11月',
    'Dec': '12月', 'Q1': '一季度', 'Q2': '二季度', 'Q3': '三季度', 'Q4': '四季度',
    'Quarter': '季度', 'Quarters': '季度', 'Last Quarter': '上季度',
    'Next Quarter': '下季度', 'This Quarter': '本季度', 'Last Month': '上月',
    'This Month': '本月', 'Last Week': '上周', 'This Week': '本周',

    # ---- 通用动作/短语 ----
    'From': '从', 'To': '至', 'Of': '的', 'And': '和', 'Or': '或',
    'With': '带', 'Without': '无', 'By': '由', 'On': '在', 'In': '在',
    'For': '用于', 'All': '全部', 'None': '无', 'Yes': '是', 'No': '否',
    'True': '真', 'False': '假', 'Required': '必填', 'Optional': '可选',
    'Default': '默认', 'Current': '当前', 'Previous': '上一', 'Next': '下一',
    'First': '首页', 'Last': '末页', 'Previous': '上一页', 'Next': '下一页',
    'Page': '页', 'Showing': '显示', 'Entries': '条', 'Total': '合计',
    'Search': '搜索', 'Filter': '筛选', 'Group By': '分组依据', 'Sort By': '排序依据',
    'Sort': '排序', 'Ascending': '升序', 'Descending': '降序', 'Clear': '清除',
    'Apply': '应用', 'Cancel': '取消', 'OK': '确定', 'Done': '完成',
    'Back': '返回', 'Continue': '继续', 'Finish': '完成', 'Start': '开始',
    'Stop': '停止', 'Pause': '暂停', 'Resume': '继续', 'Retry': '重试',
    'Remove': '移除', 'Add Row': '添加行', 'Delete Row': '删除行',
    'Insert Row': '插入行', 'Move Up': '上移', 'Move Down': '下移',
    'Collapse': '折叠', 'Expand': '展开', 'Show': '显示', 'Hide': '隐藏',
    'Show / Hide': '显示/隐藏', 'Toggle': '切换', 'Pin': '固定', 'Unpin': '取消固定',
    'Lock': '锁定', 'Unlock': '解锁', 'Archive': '归档', 'Unarchive': '取消归档',
    'Restore': '恢复', 'Duplicate': '复制', 'Rename': '重命名', 'Convert': '转换',
    'Submit': '提交', 'Amend': '修订', 'Cancel': '取消', 'Restore': '恢复',
    'Print': '打印', 'Email': '邮件', 'Share': '分享', 'Download': '下载',
    'Upload': '上传', 'Attach File': '附加文件', 'Add Comment': '添加备注',
    'Add Tag': '添加标签', 'Add Assignment': '添加分配', 'Add Follower': '添加关注者',
    'Add User': '添加用户', 'Add Filter': '添加筛选', 'Save Filter': '保存筛选',
    'Remove Filter': '移除筛选', 'Reset Filter': '重置筛选',
    'Create New': '新建', 'New Record': '新建记录', 'New Document': '新建文档',
    'Edit Record': '编辑记录', 'Delete Record': '删除记录', 'View Record': '查看记录',
    'View Document': '查看文档', 'Open Document': '打开文档',
    'Close Document': '关闭文档', 'Submit Document': '提交文档',
    'Cancel Document': '取消文档', 'Amend Document': '修订文档',
    'Print Document': '打印文档', 'Email Document': '邮件发送文档',
    'Share Document': '共享文档', 'Duplicate Document': '复制文档',
    'Delete Document': '删除文档', 'Export Document': '导出文档',
    'Import Document': '导入文档', 'Link Document': '关联文档',
    'Unlink Document': '取消关联文档', 'View Linked Document': '查看关联文档',

    # ---- 字段标签常用 ----
    'Title': '标题', 'First Name': '名字', 'Last Name': '姓氏', 'Full Name': '全名',
    'Customer Name': '客户名称', 'Supplier Name': '供应商名称', 'Company Name': '公司名称',
    'Item Name': '物料名称', 'Item Code': '物料代码', 'Item Group': '物料组',
    'Item Description': '物料描述', 'Customer Code': '客户代码',
    'Supplier Code': '供应商代码', 'Account Name': '科目名称',
    'Account Number': '科目编号', 'Account Head': '科目',
    'Posting Date': '过账日期', 'Posting Time': '过账时间',
    'Transaction Date': '交易日期', 'Transaction Type': '交易类型',
    'Transaction Number': '交易编号', 'Reference Number': '参考编号',
    'Reference Date': '参考日期', 'Reference Type': '参考类型',
    'Reference Document': '参考文档', 'Against Account': '对方科目',
    'Against': '对方', 'From Account': '来源科目', 'To Account': '目标科目',
    'From Date': '起始日期', 'To Date': '结束日期', 'From Warehouse': '来源仓库',
    'To Warehouse': '目标仓库', 'From Customer': '来源客户', 'To Customer': '目标客户',
    'From Supplier': '来源供应商', 'To Supplier': '目标供应商',
    'From Employee': '来源员工', 'To Employee': '目标员工',
    'Remarks': '备注', 'Notes': '备注', 'Comments': '备注', 'Message': '消息',
    'Subject': '主题', 'Content': '内容', 'Body': '正文', 'Summary': '摘要',
    'Details': '明细', 'Information': '信息', 'Additional Information': '附加信息',
    'More Information': '更多信息', 'Basic Information': '基本信息',
    'General Information': '一般信息', 'Other Information': '其他信息',
    'Reason': '原因', 'Remarks': '备注', 'Note': '备注',
    'Amount': '金额', 'Total Amount': '总金额', 'Net Amount': '净额',
    'Tax Amount': '税额', 'Discount Amount': '折扣额', 'Grand Total': '总计',
    'Outstanding Amount': '未结金额', 'Paid Amount': '已付金额',
    'Due Amount': '到期金额', 'Advance Paid': '预付金额', 'Balance Amount': '余额',
    'Rate': '费率', 'Price': '价格', 'Unit Price': '单价',
    'Quantity': '数量', 'Qty': '数量', 'Actual Qty': '实际数量',
    'Planned Qty': '计划数量', 'Ordered Qty': '订购数量', 'Received Qty': '收货数量',
    'Delivered Qty': '交付数量', 'Consumed Qty': '消耗数量', 'Produced Qty': '生产数量',
    'Pending Qty': '待处理数量', 'Balance Qty': '余额数量', 'Total Qty': '总数量',
    'Percentage': '百分比', 'Percent': '百分比', 'Rate of Interest': '利率',
    'Exchange Rate': '汇率', 'Conversion Factor': '换算系数',
    'UOM': '计量单位', 'Stock UOM': '库存计量单位', 'Sales UOM': '销售计量单位',
    'Purchase UOM': '采购计量单位', 'Converted Qty': '换算数量',
    'Status': '状态', 'Document Status': '单据状态', 'Workflow State': '工作流状态',
    'Priority': '优先级', 'High': '高', 'Medium': '中', 'Low': '低',
    'Urgent': '紧急', 'Normal': '普通', 'Critical': '严重',
    'Category': '类别', 'Group': '组', 'Type': '类型', 'Subtype': '子类型',
    'Classification': '分类', 'Tag': '标签', 'Tags': '标签', 'Label': '标签',
    'Color': '颜色', 'Icon': '图标', 'Image': '图片', 'Logo': '标志',
    'Owner': '所有者', 'Created By': '创建人', 'Modified By': '修改人',
    'Creation': '创建', 'Modified': '修改', 'Creation Date': '创建日期',
    'Modified Date': '修改日期', 'DocStatus': '单据状态', 'Is Active': '是否生效',
    'Is Default': '是否默认', 'Is Group': '是否组', 'Is Child Table': '是否子表',
    'Is Standard': '是否标准', 'Is Custom': '是否自定义', 'Disabled': '已禁用',
    'Enabled': '已启用', 'Read Only': '只读', 'Mandatory': '必填', 'Hidden': '隐藏',
    'Print Hidden': '打印隐藏', 'In List View': '在列表视图中', 'In Standard Filter': '在标准筛选中',
    'In Global Search': '在全局搜索中', 'Bold': '加粗', 'Unique': '唯一',
    'Translatable': '可翻译', 'Report Type': '报表类型', 'Query Report': '查询报表',
    'Script Report': '脚本报表', 'Report Builder': '报表构建器',
    'Letter Head': '信头', 'Letter Head Small': '小信头',
    'Terms and Conditions': '条款和条件', 'Terms': '条款', 'Condition': '条件',
    'Conditions': '条件', 'Note': '备注', 'Footer': '页脚', 'Header': '页眉',
    'Section Break': '分节', 'Column Break': '分栏', 'Tab Break': '选项卡',
    'Table': '表格', 'Table Break': '表格分隔', 'HTML Editor': 'HTML 编辑器',
    'Code': '代码', 'Data': '数据', 'Text': '文本', 'Long Text': '长文本',
    'Small Text': '短文本', 'Text Editor': '文本编辑器', 'Date': '日期',
    'Datetime': '日期时间', 'Time': '时间', 'Currency': '币种',
    'Int': '整数', 'Float': '浮点数', 'Check': '勾选', 'Select': '选择',
    'Link': '链接', 'Dynamic Link': '动态链接', 'Table': '表格',
    'Attach': '附件', 'Attach Image': '附加图片', 'Password': '密码',
    'Rating': '评分', 'Duration': '时长', 'Geolocation': '地理位置',

    # ---- 报表/分析后缀短语 ----
    'Report': '报表', 'Reports': '报表', 'Analysis': '分析', 'Analytics': '分析',
    'Overview': '概览', 'Dashboard': '仪表板', 'Statement': '对账单',
    'Register': '登记', 'Log': '日志', 'Summary': '汇总', 'Detail': '明细',
    'Details': '明细', 'Trends': '趋势', 'Comparison': '对比',
    'Comparison Chart': '对比图', 'Breakup': '构成', 'Ageing': '账龄',
    'Aging': '账龄', 'Pending': '待处理', 'Outstanding': '未结',
    'Exception': '异常', 'Exceptions': '异常', 'Itemwise': '按物料',
    'Customerwise': '按客户', 'Supplierwise': '按供应商', 'Partywise': '按往来单位',
    'Monthly': '按月', 'Yearly': '按年', 'Weekly': '按周', 'Daily': '按日',
    'Quarterly': '按季', 'Item-Wise': '按物料', 'Group-Wise': '按组',
    'Wise': '按', 'Based': '基于', 'Based On': '基于', 'By': '按',

    # ---- 通用后缀组合 (名词) ----
    'Template': '模板', 'Templates': '模板', 'Master': '主数据', 'Masters': '主数据',
    'Settings': '设置', 'Setup': '设置', 'Group': '组', 'Category': '类别',
    'Type': '类型', 'Types': '类型', 'List': '清单', 'Ledger': '分类账',
    'Entry': '分录', 'Order': '订单', 'Invoice': '发票', 'Note': '单',
    'Request': '申请', 'Receipt': '收货', 'Account': '科目', 'Accounts': '科目',
    'Balance': '余额', 'Rate': '费率', 'Amount': '金额', 'Quantity': '数量',
    'Count': '数量', 'Number': '编号', 'Name': '名称', 'Code': '代码',
    'Detail': '明细', 'Details': '明细', 'Item': '物料', 'History': '历史',
    'Log': '日志', 'Report': '报表', 'Chart': '图表', 'Map': '图',
    'Calendar': '日历', 'Timeline': '时间线', 'Profile': '资料',
    'Schedule': '计划', 'Planning': '计划', 'Plan': '计划', 'Summary': '汇总',

    # ---- Getting Started / Onboarding 步骤 ----
    'Quality Setup': '质量设置', 'Asset Setup': '资产设置', 'Stock Setup': '库存设置',
    'Website Setup': '网站设置', 'Integration Setup': '集成设置',
    'Customization Setup': '自定义设置', 'HR Setup': '人力资源设置',
    'CRM Setup': 'CRM 设置', 'Selling Setup': '销售设置', 'Buying Setup': '采购设置',
    'Manufacturing Setup': '制造设置', 'Accounting Setup': '会计设置',
    'Projects Setup': '项目设置', 'Support Setup': '支持设置', 'Education Setup': '教育设置',
    'Create Item': '新建物料', 'Create Project': '新建项目', 'Create Task': '新建任务',
    'Create Employee': '新建员工', 'Create Department': '新建部门',
    'Create Holiday List': '新建假日清单', 'Create Leave Type': '新建请假类型',
    'Create Asset Category': '新建资产类别', 'Create Asset': '新建资产',
    'Create Quality Goal': '新建质量目标', 'Create Inspection': '新建检验',
    'Create Website Page': '新建网页', 'Create Blog Post': '新建博客文章',
    'Configure Email': '配置邮件', 'Configure Integration': '配置集成',
    'Customize Form': '自定义表单', 'Create Custom Field': '新建自定义字段',
    'Create Custom Role': '新建自定义角色', 'Create Print Format': '新建打印格式',
    'Create User': '新建用户', 'Create Role': '新建角色', 'Create Customer': '新建客户',
    'Create Supplier': '新建供应商', 'Create Item Group': '新建物料组',
    'Create Warehouse': '新建仓库', 'Create Account': '新建科目',
    'Create Company': '新建公司', 'Create Department': '新建部门',

    # ---- DataTable / 前端 ----
    'Showing _START_ to _END_ of _TOTAL_ entries': '显示 _START_ 到 _END_ 条，共 _TOTAL_ 条',
    'Showing 0 to 0 of 0 entries': '显示 0 到 0 条，共 0 条',
    'No matching records found': '未找到匹配记录',
    'No data available in table': '表中暂无数据',
    'CSV': 'CSV', 'Excel': 'Excel', 'PDF': 'PDF',
    'First': '首页', 'Previous': '上一页', 'Next': '下一页', 'Last': '末页',
    'All': '全部', 'Activate to sort column ascending': '点击升序排列',
    'Activate to sort column descending': '点击降序排列',
    'entries': '条', 'of': '/', 'to': '至', 'filtered from': '从...过滤',
    'Show _MENU_ entries': '显示 _MENU_ 条',
    'Nothing found': '未找到', 'Processing...': '处理中...', 'Please wait...': '请稍候...',
    'Search:': '搜索：', 'Column visibility': '列可见性',
    'Copy to clipboard': '复制到剪贴板', 'Copy': '复制',
    'Activate to sort': '点击排序', 'Select columns to display': '选择要显示的列',
    'Drag columns to reorder': '拖动列以重新排序',
    'Loading': '加载中', 'Load more': '加载更多', 'No more records': '没有更多记录',
    'Page _PAGE_ of _PAGES_': '第 _PAGE_ 页，共 _PAGES_ 页',
    'Showing': '显示', 'to': '至', 'of': '/', 'entries': '条',
    'first': '首页', 'last': '末页', 'next': '下一页', 'previous': '上一页',

    # === 补充词表 (深度覆盖) ===
    'API': 'API', 'API Access': 'API 访问', 'API Key': 'API 密钥',
    'API Key cannot be regenerated': 'API 密钥无法重新生成', 'API Method': 'API 方法',
    'Access': '访问', 'Access Key': '访问密钥', 'Access Key Secret': '访问密钥',
    'Access not allowed from this IP Address': '不允许从此 IP 地址访问',
    'Action': '操作', 'Actions': '操作', 'Action Label': '操作标签',
    'Action Complete': '操作完成', 'Action / Route': '操作 / 路由',
    'Activate': '激活', 'Active Directory': '活动目录',
    'Address Line 1': '地址行 1', 'Address Line 2': '地址行 2', 'Addresses': '地址',
    'Administration': '管理', 'After Cancel': '取消后', 'After Delete': '删除后',
    'After Insert': '插入后', 'After Save': '保存后', 'After Submission': '提交后',
    'After Submit': '提交后', 'Aggregate': '聚合', 'Aggregate Function Based On': '聚合函数基于',
    'Function': '函数', 'Based On': '基于', 'Alert': '提醒', 'Alerts': '提醒',
    'Alerts and Notifications': '提醒与通知', 'Align': '对齐', 'Align Right': '右对齐',
    'All Day': '全天', 'All Records': '全部记录',
    'Allot Points To Assigned Users': '分配积分给指定用户', 'Allow': '允许',
    'Allow API Indexing Access': '允许 API 索引访问', 'Allow Auto Repeat': '允许自动重复',
    'Allow Editing After Submit': '允许提交后编辑', 'Allow Google Calendar Access': '允许谷歌日历访问',
    'Allow Google Contacts Access': '允许谷歌联系人访问', 'Allow Google Drive Access': '允许谷歌云端硬盘访问',
    'Allow Guest': '允许访客', 'Allow Guest to comment': '允许访客评论',
    'Allow Guests to Upload Files': '允许访客上传文件', 'Allow Modules': '允许模块',
    'Allow Multiple Responses': '允许多个回复', 'Allow document creation via Email': '允许通过邮件创建文档',
    'Allowed File Extensions': '允许的文件扩展名', 'Allowed In Mentions': '允许在@提及中',
    'Allowed Modules': '允许的模块', 'Alternative Email ID': '备选邮件 ID',
    'Always use this name as sender name': '始终使用此名称作为发件人名称',
    'Amend Counter': '修订计数', 'Amend': '修订', 'Counter': '计数器',
    'About Us': '关于我们', 'Route': '路由', 'Routing': '路由',
    'Cover Image': '封面图片', 'Featured': '精选', 'Post': '文章', 'Mention': '提及',
    'Indexing': '索引', 'Directory': '目录', 'Sender': '发件人', 'Guest': '访客',
    'Extension': '扩展名', 'Extensions': '扩展名', 'Multiple': '多个', 'Response': '回复',
    'Responses': '回复', 'Creation': '创建', 'Via': '通过', 'Fraction': '分数',
    'Cent': '分', 'Synced': '已同步', 'Google': '谷歌', 'Google Calendar': '谷歌日历',
    'Google Contacts': '谷歌联系人', 'Google Drive': '谷歌云端硬盘', 'Calendar': '日历',
    'Contacts': '联系人', 'Drive': '云端硬盘', 'Document': '文档', 'Documents': '文档',
    'Difference': '差异', 'Variance': '差异', 'Margin': '毛利', 'Markup': '加价',
    'Record': '记录', 'Records': '记录', 'Right': '右', 'Left': '左',
    'Administrator': '管理员', 'Administrators': '管理员', 'System': '系统',
    'System Manager': '系统管理员', 'Standard': '标准', 'Custom': '自定义',
    'Value': '值', 'Values': '值', 'Key': '键', 'Keys': '键', 'Secret': '密钥',
    'Token': '令牌', 'Password': '密码', 'Username': '用户名', 'URL': '网址',
    'Method': '方法', 'Header': '页眉', 'Body': '正文', 'Request': '请求',
    'Response': '响应', 'Validation': '校验', 'Required': '必填', 'Optional': '可选',
    'Feature': '功能', 'Features': '功能', 'Option': '选项', 'Options': '选项',
    'Item': '项', 'Items': '项', 'Field': '字段', 'Fields': '字段',
    'Column': '列', 'Columns': '列', 'Row': '行', 'Rows': '行',
    'Table': '表', 'Tables': '表', 'Button': '按钮', 'Buttons': '按钮',
    'Link': '链接', 'Links': '链接', 'Icon': '图标', 'Color': '颜色',
    'Size': '大小', 'Width': '宽度', 'Height': '高度', 'Length': '长度',
    'Weight': '重量', 'Volume': '体积', 'Area': '面积', 'Sum': '合计',
    'Average': '平均', 'Minimum': '最小', 'Maximum': '最大', 'Net': '净',
    'Gross': '毛',     'Add': '添加', 'Remove': '移除',

    # === 高频状态/短语补充 ===
    'In Progress': '进行中', 'Not Started': '未开始', 'On Track': '正常',
    'At Risk': '有风险', 'Blocked': '受阻', 'Delayed': '延期', 'Delayed': '延期',
    'Per Unit': '每单位', 'Per Item': '每项', 'Per Hour': '每小时', 'Per Day': '每天',
    'As of Date': '截至日期', 'As on Date': '截至日期',
    'For Your Information': '供参考', 'Not Applicable': '不适用', 'N/A': '不适用',
    'TBD': '待定', 'TBA': '待定', 'ETA': '预计到达', 'On Time': '准时',
    'Late': '迟到', 'Early': '提前', 'Upcoming': '即将到来', 'Past': '过去',
    'Recurring': '周期性', 'One Time': '一次性', 'Ad-hoc': '临时', 'Planned': '计划',
    'Unplanned': '未计划', 'Actual': '实际', 'Estimated': '预计', 'Budgeted': '预算',
    'For Supplier': '用于供应商', 'For Customer': '用于客户', 'For Item': '用于物料',
    'All Selected': '全部已选', 'None Selected': '未选择', 'Select All': '全选',
    'Clear All': '清除全部', 'Apply Filter': '应用筛选', 'Reset Filter': '重置筛选',
    'Save Filter': '保存筛选', 'Add Filter': '添加筛选', 'Remove Filter': '移除筛选',
    'No Result': '无结果', 'No Record': '无记录', 'No Data': '无数据',
    'Load More': '加载更多', 'Show Less': '收起', 'Show More': '展开',
    'Are you sure': '您确定吗', 'Confirm Delete': '确认删除', 'Confirm Submit': '确认提交',
    'Confirm Cancel': '确认取消', 'This action cannot be undone': '此操作无法撤销',
}

# ======================================================================
# 递归组合规则
# PREFIX_RULES: 前缀动词 (动词 + 核心词)
# SUFFIX_RULES: 后缀名词 (核心词 + 后缀)
# 核心词递归翻译时只应用 SUFFIX_RULES (避免动词嵌套)
# ======================================================================
PREFIX_RULES = [
    (r'^Create (.+)$', '新建'),
    (r'^New (.+)$', '新建'),
    (r'^Add (.+)$', '添加'),
    (r'^View (.+)$', '查看'),
    (r'^Open (.+)$', '打开'),
    (r'^Edit (.+)$', '编辑'),
    (r'^Delete (.+)$', '删除'),
    (r'^Remove (.+)$', '移除'),
    (r'^Submit (.+)$', '提交'),
    (r'^Cancel (.+)$', '取消'),
    (r'^Make (.+)$', '创建'),
    (r'^Update (.+)$', '更新'),
    (r'^Review (.+)$', '检查'),
    (r'^Configure (.+)$', '配置'),
    (r'^Select (.+)$', '选择'),
    (r'^Search (.+)$', '搜索'),
    (r'^Print (.+)$', '打印'),
    (r'^Export (.+)$', '导出'),
    (r'^Import (.+)$', '导入'),
    (r'^Generate (.+)$', '生成'),
    (r'^Close (.+)$', '关闭'),
    (r'^Approve (.+)$', '审批'),
    (r'^Reject (.+)$', '拒绝'),
    (r'^Enable (.+)$', '启用'),
    (r'^Disable (.+)$', '禁用'),
    (r'^Assign (.+)$', '分配'),
    (r'^Unassign (.+)$', '取消分配'),
    (r'^Clone (.+)$', '克隆'),
    (r'^Copy (.+)$', '复制'),
    (r'^Merge (.+)$', '合并'),
    (r'^Split (.+)$', '拆分'),
    (r'^Link (.+)$', '关联'),
    (r'^Unlink (.+)$', '取消关联'),
    (r'^Download (.+)$', '下载'),
    (r'^Upload (.+)$', '上传'),
    (r'^Send (.+)$', '发送'),
    (r'^Start (.+)$', '开始'),
    (r'^Stop (.+)$', '停止'),
    (r'^Reset (.+)$', '重置'),
    (r'^Refresh (.+)$', '刷新'),
    (r'^Restore (.+)$', '恢复'),
    (r'^Archive (.+)$', '归档'),
    (r'^Rename (.+)$', '重命名'),
    (r'^Convert (.+)$', '转换'),
    (r'^Fetch (.+)$', '获取'),
    (r'^Get (.+)$', '获取'),
    (r'^Set (.+)$', '设置'),
    (r'^Show (.+)$', '显示'),
    (r'^Hide (.+)$', '隐藏'),
    (r'^Manage (.+)$', '管理'),
    (r'^Allow (.+)$', '允许'),
]

SUFFIX_RULES = [
    (r'^(.+?) Trend$', '趋势'),
    (r'^(.+?) Trends$', '趋势'),
    (r'^(.+?) Summary$', '汇总'),
    (r'^(.+?) Analysis$', '分析'),
    (r'^(.+?) Analytics$', '分析'),
    (r'^(.+?) Overview$', '概览'),
    (r'^(.+?) Setup$', '设置'),
    (r'^(.+?) Settings$', '设置'),
    (r'^(.+?) Details$', '明细'),
    (r'^(.+?) Detail$', '明细'),
    (r'^(.+?) List$', '清单'),
    (r'^(.+?) Report$', '报表'),
    (r'^(.+?) Reports$', '报表'),
    (r'^(.+?) Dashboard$', '仪表板'),
    (r'^(.+?) Template$', '模板'),
    (r'^(.+?) Templates$', '模板'),
    (r'^(.+?) Master$', '主数据'),
    (r'^(.+?) Masters$', '主数据'),
    (r'^(.+?) Group$', '组'),
    (r'^(.+?) Category$', '类别'),
    (r'^(.+?) Type$', '类型'),
    (r'^(.+?) Types$', '类型'),
    (r'^(.+?) Status$', '状态'),
    (r'^(.+?) Date$', '日期'),
    (r'^(.+?) Rate$', '费率'),
    (r'^(.+?) Amount$', '金额'),
    (r'^(.+?) Quantity$', '数量'),
    (r'^(.+?) Count$', '数量'),
    (r'^(.+?) Balance$', '余额'),
    (r'^(.+?) Ledger$', '分类账'),
    (r'^(.+?) Entry$', '分录'),
    (r'^(.+?) Entries$', '分录'),
    (r'^(.+?) Order$', '订单'),
    (r'^(.+?) Orders$', '订单'),
    (r'^(.+?) Invoice$', '发票'),
    (r'^(.+?) Invoices$', '发票'),
    (r'^(.+?) Note$', '单'),
    (r'^(.+?) Notes$', '单'),
    (r'^(.+?) Request$', '申请'),
    (r'^(.+?) Receipt$', '收货'),
    (r'^(.+?) Account$', '科目'),
    (r'^(.+?) Accounts$', '科目'),
    (r'^(.+?) Statement$', '对账单'),
    (r'^(.+?) Register$', '登记'),
    (r'^(.+?) Log$', '日志'),
    (r'^(.+?) Chart$', '图表'),
    (r'^(.+?) Map$', '图'),
    (r'^(.+?) Calendar$', '日历'),
    (r'^(.+?) Profile$', '资料'),
    (r'^(.+?) Schedule$', '计划'),
    (r'^(.+?) Plan$', '计划'),
    (r'^(.+?) Planning$', '计划'),
    (r'^(.+?) Comparison$', '对比'),
    (r'^(.+?) Breakup$', '构成'),
    (r'^(.+?) Ageing$', '账龄'),
    (r'^(.+?) Aging$', '账龄'),
    (r'^(.+?) Pending$', '待处理'),
    (r'^(.+?) Outstanding$', '未结'),
    (r'^(.+?) Exception$', '异常'),
    (r'^(.+?) Exceptions$', '异常'),
    (r'^(.+?) Itemwise$', '按物料'),
    (r'^(.+?) Customerwise$', '按客户'),
    (r'^(.+?) Supplierwise$', '按供应商'),
    (r'^(.+?) Partywise$', '按往来单位'),
    (r'^(.+?) Wise$', '按'),
    (r'^(.+?) Monthly$', '按月'),
    (r'^(.+?) Yearly$', '按年'),
    (r'^(.+?) Weekly$', '按周'),
    (r'^(.+?) Daily$', '按日'),
    (r'^(.+?) Quarterly$', '按季'),
    (r'^(.+?) History$', '历史'),
    (r'^(.+?) ago$', '前'),
    (r'^(.+?) Based On$', '基于'),
]


def _lookup(s):
    if s in TERM_MAP:
        return TERM_MAP[s]
    sl = s.lower()
    for k, v in TERM_MAP.items():
        if k.lower() == sl:
            return v
    return None


def _apply_prefix(rgx, verb, text):
    m = re.match(rgx, text)
    if not m:
        return None
    noun = m.group(1).strip()
    inner = core(noun)
    if inner is None:
        inner = noun
    res = verb + inner
    return res if res != text else None


def _apply_suffix(rgx, suffix, text):
    m = re.match(rgx, text)
    if not m:
        return None
    noun = m.group(1).strip()
    inner = core(noun)
    if inner is None:
        inner = noun
    res = inner + suffix
    return res if res != text else None


def core(noun):
    """核心词翻译: 仅用 TERM_MAP + 后缀规则 (避免动词嵌套)"""
    noun = noun.strip()
    if not noun:
        return None
    r = _lookup(noun)
    if r:
        return r
    m = re.match(r'^(\d+) (.+)$', noun)
    if m:
        return m.group(1) + ' ' + (core(m.group(2)) or m.group(2))
    for rgx, suffix in SUFFIX_RULES:
        res = _apply_suffix(rgx, suffix, noun)
        if res:
            return res
    return None


def translate_term(text):
    if not text or not text.strip():
        return None
    ts = text.strip()
    # 1. 精确匹配
    r = _lookup(ts)
    if r:
        return r
    # 1.5 数字 + 单位 (顶层)
    m = re.match(r'^(\d+) (.+)$', ts)
    if m:
        sub = translate_term(m.group(2))
        if sub and sub != m.group(2):
            res = m.group(1) + ' ' + sub
            if res != ts:
                return res
    # 2. 前缀动词规则
    for rgx, verb in PREFIX_RULES:
        res = _apply_prefix(rgx, verb, ts)
        if res:
            return res
    # 3. 后缀名词规则
    for rgx, suffix in SUFFIX_RULES:
        res = _apply_suffix(rgx, suffix, ts)
        if res:
            return res
    # 4. 斜杠分隔
    if ' / ' in ts:
        left, right = ts.split(' / ', 1)
        l = translate_term(left)
        r = translate_term(right)
        if l and r:
            return l + ' / ' + r
    return None


def main():
    base = os.path.dirname(os.path.abspath(__file__))

    # 额外前端硬编字符串 (列表: (原文, 译文))
    extra = [
        ('Getting Started', '入门指南'), ('List View', '列表视图'),
        ('Saved Filters', '已保存筛选'), ('Skip All', '全部跳过'),
        ('Your Shortcuts', '快捷方式'), ('Reports & Masters', '报表与主数据'),
        ('Last Year', '去年'), ('Last synced', '最后同步'),
        ('Notification', '通知'), ('Filters', '筛选器'), ('Created', '创建于'),
        ('Advance Payment', '预付款'), ('Billing Status', '计费状态'),
        ('Delivery Status', '交货状态'), ('Customer Name', '客户名称'),
        ('Company Details', '公司详情'), ('Contact Mobile No', '联系人手机号'),
        ('Email is required to create a user', '创建用户必须填写邮箱'),
        ('Enable Email Notifications', '启用邮件通知'),
        ('Disable Likes', '禁用点赞'), ('Disable Sidebar Stats', '禁用侧边栏统计'),
        ('Show Percentage Stats', '显示百分比统计'),
        ('Reset Dashboard Customizations', '重置仪表板自定义'),
        ('Select Kanban', '选择看板'), ('Select Workflow', '选择工作流'),
        ('UI Tour', '界面导览'), ('Onboarding Step', '引导步骤'),
        ('Job Name', '作业名称'), ('Button Rounded Corners', '按钮圆角'),
        ('Allow Auto Repeat', '允许自动重复'),
        ('Content (HTML)', '内容 (HTML)'), ('Meta Title', '元标题'),
        ('Navigation Settings', '导航设置'), ('Show Full Form?', '显示完整表单？'),
        ('Digits', '数字'), ('Timeseries', '时间序列'),
        ('Google Calendar', '谷歌日历'), ('Awaiting password', '等待密码'),
        ('Last Quarter', '上季度'),
        ('Updated Successfully', '更新成功'), ('Rebuild Tree', '重建树'),
        ('Enabled Scheduler', '已启用调度器'),
        ('Learn about Web Pages', '了解网页'),
        ('File {0} not found', '文件 {0} 未找到'),
        ('Invalid DocType: {0}', '无效的文档类型: {0}'),
        ('Please find attached {0}: {1}', '请查收附件 {0}: {1}'),
        ('{0} is less than {1}', '{0} 小于 {1}'),
        ('{count} row selected', '已选择 {count} 行'),
        ('Log In To {0}', '登录到 {0}'),
        ('User {0} is not permitted', '用户 {0} 无权访问'),
        ('Search for {0}', '搜索 {0}'),
        ('{0} M', '{0} 米'), ('Force Stop job', '强制停止任务'),
        ('No Images', '暂无图片'), ('No changes to sync', '无变更需要同步'),
        ('Deleting {0} records...', '正在删除 {0} 条记录...'),
        ('Import template should contain a Header', '导入模板应包含表头'),
        ('Newsletter should have atleast one recipient', '邮件至少需要一个收件人'),
        ('Enable developer mode', '启用开发者模式'),
        ('Cannot edit Standard charts', '无法编辑标准图表'),
        ('Cannot delete standard field', '无法删除标准字段'),
        ('You can hide it instead', '您可以改为隐藏它'),
        ('Normalized Query', '标准化查询'),
        ('Use Report Chart', '使用报表图表'),
        ('Index Web Pages for Search', '索引网页以供搜索'),
        ('Send Notifications For Documents Followed By Me', '关注文档时发送通知'),
        ('Default value for {0} must be in the list', '{0} 的默认值必须在选项列表中'),
        ('Make {0}', '设为 {0}'),
        ('Combining invoice portion must equal 100%', '合并发票部分必须等于100%'),
        ('Paid From', '付款自'), ('Duplicate Payment Schedule selected', '选择了重复付款计划'),
        ('Create Asset Location', '新建资产位置'),
        ('Cost Center Allocation Percentage', '成本中心分配比例'),
        ('BOM recursion: {1} cannot be parent or child of {0}', 'BOM 递归: {1} 不能是 {0} 的父级或子级'),
        ('Invalid Discount Amount', '无效的折扣金额'),
        ('Cannot set quantity less than received quantity', '不能将数量设为小于接收数量'),
        ('GL Balance', '总账余额'),
        ('All items already have linked Quality Inspection', '所有项已关联质检'),
        ('Creating {} out of {} {}', '正在创建 {}/{} {}'),
        ('Could not update the header row', '无法更新表头行'),
        ('You can set up the rule to split', '您可以设置规则来拆分'),
        ('Company Bank Account', '公司银行账户'), ('Right Child', '右侧子级'),
        ('Left Child', '左侧子级'), ('Difference Value', '差值'),
        ('Total Ledgers', '总账'), ('No Unreconciled Payments', '无未对账付款'),
        ('Serial No Reserved', '序列号已预留'), ('Consumable', '可消耗'),
        ('Raw Material Warehouse', '原材料仓库'),
        ('Search by item code, serial number or barcode', '按物料代码/序列号/条码搜索'),
        ("Customer's Purchase Order Date", '客户的采购订单日期'),
        ('Include Returned Invoices', '包含退货发票'),
        ('Show balances in Chart of Accounts', '显示科目余额图表'),
        ('Stock and Manufacturing', '库存与制造'),
        ('Chart Preview', '图表预览'), ('Is Default Account', '是否为默认科目'),
        ('{0} to {1}', '{0} 至 {1}'), ('Disabled items cannot be selected', '已禁用的项无法选择'),
        ('Installation Status', '安装状态'), ('Wavelength In Gigametres', '波长（吉米）'),
        ('Combined invoice portion must equal 100%', '合并发票部分必须等于100%'),
        ('Coupon Name', '优惠券名称'), ('All items are already requested', '所有项已请求'),
        ('POS Profile {0} cannot be disabled', 'POS 配置 {0} 不能被禁用'),
        ('Warehouse Disabled?', '仓库已禁用？'),
        ('Customer Warehouse {0} does not belong', '客户仓库 {0} 不属于'),
        ('Fetch valuation rate for internal Transaction', '获取内部交易的估值率'),
        ('Base Change Amount', '基础变更金额'), ('ISSN', 'ISSN'),
        ('Rename Attribute Value in Item Attribute', '重命名物料属性中的属性值'),
        ('Value of Scrapped Asset', '报废资产价值'), ('Peck (UK)', '英制配克'),
        ('Poundal', '磅达'),
        ('Pound/Gallon (UK)', '英制磅/加仑'), ('Referral Sales Partner', '推荐销售伙伴'),
        ('Telephony Call Type', '电话呼叫类型'), ('Deduct Tax On Basis', '按基数扣除税'),
        ('Only one {0} entry can be created', '只能创建一个 {0} 条目'),
        ('User Forum', '用户论坛'), ('Reposting for Vouchers Completed', '凭证重新发布完成'),
        ('Allow Resetting SLA from Support Settings', '允许从支持设置重置SLA'),
        ('Goals', '目标'), ('Adding Lead to Prospect...', '正在将线索转为潜在客户...'),
        ('Total Vendor Invoices Cost', '供应商发票总成本'),
        ('Item Price created at rate {0}', '物料价格以费率 {0} 创建'),
        ('Material Transferred for Subcontract', '委外物料转移'),
        ('Make Difference Entry', '创建差异分录'),
        ('No of Workstations', '工作站数量'),
        ('POS Invoices will be unconsolidated', 'POS 发票将被取消合并'),
        ('Quality Meeting Minutes', '质量会议纪要'),
        ('Contact Mobile No', '联系人手机号'),
        ('Watt', '瓦特'), ('Nanocoulomb', '纳库仑'),
        ('Difference Qty', '差异数量'),
        ('Items & Pricing', '物料与定价'), ('Products & Services', '产品与服务'),
        ('Accounts', '账目'), ('Banking', '银行'), ('Loans', '贷款'),
        ('Payments', '付款'), ('Taxes', '税'), ('Pricing', '定价'),
        ('Buying', '采购'), ('Selling', '销售'), ('Stock', '库存'),
        ('Manufacturing', '制造'), ('Projects', '项目'), ('CRM', 'CRM'),
        ('Support', '支持'), ('Human Resources', '人力资源'),
        ('Quality', '质量'), ('Website', '网站'), ('Settings', '设置'),
        ('Utilities', '工具'), ('Domains', '域'),
        ('Human Resources', '人力资源'), ('Assets', '资产'),
    ]

    pairs = []          # 新填充 (空->有) + extra
    po_filled = 0
    po_total_empty = 0

    # 1. 填充 .po 空翻译 + 收集新译文
    for po_name in ['frappe_zh.po', 'erpnext_zh.po']:
        po_path = os.path.join(base, po_name)
        if not os.path.exists(po_path):
            print(f'跳过 (文件不存在): {po_path}')
            continue
        po = polib.pofile(po_path)
        filled = 0
        for entry in po:
            if not entry.msgid or not entry.msgid.strip():
                continue  # 空 msgid (header)
            if entry.msgid_plural:
                continue  # 复数, 跳过
            if entry.msgstr and entry.msgstr.strip():
                pairs.append((entry.msgid, entry.msgstr))  # 已有翻译(含本轮刚填的) 一并收集
                continue
            po_total_empty += 1
            tr = translate_term(entry.msgid)
            if tr:
                entry.msgstr = tr
                pairs.append((entry.msgid, tr))
                filled += 1
        po.save(po_path)
        po_filled += filled
        print(f'{po_name}: 空条目={po_total_empty} (本文件累计), 本轮新填充={filled}')

    # 2. extra 列表
    for s, t in extra:
        pairs.append((s, t))

    # 3. 输出 JSONL
    jsonl_path = os.path.join(base, 'translations_data_v4.jsonl')
    seen = set()
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for s, t in pairs:
            if s in seen:
                continue
            seen.add(s)
            f.write(json.dumps([s, t], ensure_ascii=False) + '\n')
    print(f'\nJSONL: {len(seen)} 对 -> {jsonl_path}')
    print(f'本轮 .po 新填充合计: {po_filled}')
    print(f'含 extra 后待导入 DB 的译文对: {len(seen)}')


if __name__ == '__main__':
    main()
