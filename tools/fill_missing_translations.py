#!/usr/bin/env python3
"""
ERPNext 翻译填充工具 v2
- 填充 .po 空翻译（~12000 条）
- 额外补全前端硬编码字符串（不在 .po 中的）
- 输出填充后的 .po + 完整 SQL 导入文件
"""

import re
import os
import polib
import uuid

# ============================================================
# 超大术语映射表（按使用频率排序）
# ============================================================
TERM_MAP = {
    # ======== 通用 UI（最高频）========
    'Notification': '通知', 'Notifications': '通知', 'Notification Settings': '通知设置',
    'List View': '列表视图', 'Saved Filters': '已保存筛选', 'Skip All': '全部跳过',
    'Getting Started': '入门指南', 'Your Shortcuts': '快捷方式',
    'Reports & Masters': '报表与主数据', 'Last Year': '去年',
    'Last synced': '最后同步', '0% completed': '0% 完成',
    "You haven't created": '您尚未创建', 'Create your first': '创建您的第一个',
    'yet': '', 'Filters': '筛选器', 'Created': '创建于',
    'ID': '编号', 'Date': '日期', 'Name': '名称', 'Type': '类型',
    'Status': '状态', 'Description': '描述', 'Company': '公司',
    'Customer': '客户', 'Supplier': '供应商', 'Item': '物料', 'Items': '物料',
    'User': '用户', 'Role': '角色', 'Email': '邮箱', 'Phone': '电话',
    'Address': '地址', 'Amount': '金额', 'Total': '合计', 'Quantity': '数量',
    'Rate': '单价', 'Price': '价格', 'Warehouse': '仓库', 'Account': '科目',
    'Tax': '税', 'Taxes': '税费', 'Discount': '折扣', 'Attachment': '附件',
    'Comment': '评论', 'Note': '备注', 'Settings': '设置', 'Setup': '设置',
    'Create': '新建', 'Save': '保存', 'Delete': '删除', 'Cancel': '取消',
    'Submit': '提交', 'Update': '更新', 'Edit': '编辑', 'View': '查看',
    'Search': '搜索', 'Print': '打印', 'Export': '导出', 'Import': '导入',
    'Download': '下载', 'Upload': '上传', 'Send': '发送', 'Approve': '批准',
    'Reject': '拒绝', 'Close': '关闭', 'Back': '返回', 'Next': '下一步',
    'Previous': '上一步', 'Yes': '是', 'No': '否', 'OK': '确定',
    'Apply': '应用', 'Reset': '重置', 'Clear': '清除', 'Select': '选择',
    'More': '更多', 'Details': '详情', 'Summary': '摘要', 'Help': '帮助',
    'Home': '首页', 'Dashboard': '仪表板', 'Module': '模块', 'Menu': '菜单',

    # ======== 销售 ========
    'Selling Setup': '销售设置', 'Sales Order': '销售订单', 'Sales Orders': '销售订单',
    'Sales Invoice': '销售发票', 'Sales Invoices': '销售发票',
    'Quotation': '报价单', 'Quotations': '报价单',
    'Delivery Note': '送货单', 'Delivery Notes': '送货单',
    'Customer Group': '客户组', 'Territory': '地区',
    'Sales Person': '销售人员', 'Sales Team': '销售团队',
    'Campaign': '活动', 'Lead': '线索', 'Leads': '线索',
    'Opportunity': '商机', 'Opportunities': '商机',
    'Create Customer': '新建客户', 'Create Item': '新建物料',
    'Create Sales Invoice': '新建销售发票', 'Create Sales Order': '新建销售订单',
    'View Sales Order Analysis': '查看销售订单分析',
    'Review Selling Settings': '检查销售设置', 'Selling': '销售', 'POS': 'POS',
    'Sales Order Trends': '销售订单趋势', 'Sales Invoice Trends': '销售发票趋势',
    'Quotation Trends': '报价单趋势',

    # ======== 采购 ========
    'Buying Setup': '采购设置', 'Purchase Order': '采购订单', 'Purchase Orders': '采购订单',
    'Purchase Invoice': '采购发票', 'Purchase Invoices': '采购发票',
    'Purchase Receipt': '采购入库', 'Purchase Receipts': '采购入库',
    'Purchase Quotation': '采购报价单', 'Supplier Quotation': '供应商报价',
    'Supplier Group': '供应商组', 'Create supplier': '新建供应商',
    'Create Purchase Invoice': '新建采购发票', 'Create Purchase Order': '新建采购订单',
    'View Purchase Order Analysis': '查看采购订单分析',
    'Review Buying Settings': '检查采购设置', 'Buying': '采购',
    'Request for Quotation': '询价单', 'Subcontracting': '委外',
    'Subcontracted': '委外', 'Subcontract Order': '委外订单',
    'Subcontract Orders': '委外订单', 'Purchase Order Trends': '采购订单趋势',
    'Purchase Receipt Trends': '采购入库趋势', 'Purchase Invoice Trends': '采购发票趋势',
    'Supplier': '供应商', 'Suppliers': '供应商',

    # ======== 库存 ========
    'Stock Entry': '库存分录', 'Stock Entries': '库存分录',
    'Stock Level': '库存水平', 'Stock Reconciliation': '库存调整',
    'Stock Balance': '库存余额', 'Stock Ledger': '库存明细账',
    'Material Request': '物料需求', 'Material Requests': '物料需求',
    'Stock': '库存', 'Inventory': '库存', 'Batch': '批次',
    'Serial No': '序列号', 'Barcode': '条形码', 'Bin': '库位',
    'Bins': '库位', 'Warehouse Type': '仓库类型',
    'Item Group': '物料组', 'Item Groups': '物料组',
    'Brand': '品牌', 'Manufacturer': '制造商',
    'Available Stock': '可用库存', 'Reserved Stock': '预留库存',
    'Actual Stock': '实际库存', 'Projected Stock': '预计库存',
    'Stock Projected Qty': '库存预计数量', 'Stock Qty': '库存数量',

    # ======== 制造 ========
    'Manufacturing Setup': '制造设置', 'Work Order': '工单', 'Work Orders': '工单',
    'Production Plan': '生产计划', 'Production Plans': '生产计划',
    'BOM': '物料清单', 'BOMs': '物料清单', 'Bill of Materials': '物料清单',
    'Operation': '工序', 'Operations': '工序',
    'Workstation': '工作站', 'Workstations': '工作站',
    'Job Card': '作业卡', 'Job Cards': '作业卡',
    'Quality Inspection': '质检', 'Quality Inspections': '质检',
    'Raw Material': '原材料', 'Raw Materials': '原材料',
    'Finished Good': '成品', 'Finished Goods': '成品',
    'Semi Finished Good': '半成品', 'WIP Work Orders': '在制工单',
    'Create Raw Material': '新建原材料', 'Create Finished Good': '新建成品',
    'Create Operation': '新建工序', 'Create Bill of Materials': '新建物料清单',
    'Create Work Order': '新建工单', 'View Work Order Summary': '查看工单汇总',
    'Review Manufacturing Settings': '检查制造设置', 'Manufacturing': '制造',
    'Timesheet': '工时表', 'Timesheets': '工时表',
    'Downtime Entry': '停机记录', 'Downtime Entries': '停机记录',
    'BOM Creator': 'BOM 创建器', 'BOM更新工具': 'BOM 更新工具',
    'Downtime Entry': '停机记录', 'Work Instruction': '作业指示',
    'Work Instructions': '作业指示', 'Quality Inspection Summary': '质检汇总',

    # ======== 财务 ========
    'Trial Balance': '试算表', 'Balance Sheet': '资产负债表',
    'Profit and Loss': '损益表', 'Income Statement': '利润表',
    'Cash Flow': '现金流量表', 'Bank Reconciliation': '银行对账',
    'General Ledger': '总账', 'Accounts Payable': '应付账款',
    'Accounts Receivable': '应收账款', 'Payment': '付款', 'Payments': '付款',
    'Payment Entry': '付款分录', 'Journal Entry': '日记账分录',
    'Period': '会计期间', 'Fiscal Year': '财年', 'Budget': '预算',
    'Expense Claim': '费用报销', 'Invoice': '发票', 'Invoices': '发票',
    'Debit': '借方', 'Credit': '贷方', 'Tax Template': '税模板',
    'Pricing Rule': '价格规则', 'Cost Center': '成本中心',
    'Cost Centers': '成本中心', 'Mode of Payment': '付款方式',
    'Currency': '币种', 'Currencies': '币种',
    'Exchange Rate': '汇率', 'Tax Category': '税分类',
    'Accounts Payable Summary': '应付账款汇总',
    'Accounts Receivable Summary': '应收账款汇总',
    'Bank Clearance Summary': '银行清算汇总',
    'Gross Profit': '毛利润', 'Net Profit': '净利润',
    'Revenue': '收入', 'Expenses': '费用', 'Assets': '资产',
    'Liabilities': '负债', 'Equity': '权益',

    # ======== 项目 ========
    'Project': '项目', 'Projects': '项目', 'Project Setup': '项目设置',
    'Task': '任务', 'Tasks': '任务', 'Milestone': '里程碑',
    'Time Log': '工时记录', 'Project Summary': '项目汇总',
    'Review Project Settings': '检查项目设置',
    'Project Tasks': '项目任务', 'Project User': '项目用户',

    # ======== HR ========
    'Employee': '员工', 'Employees': '员工', 'Department': '部门',
    'Departments': '部门', 'Designation': '职位', 'Designations': '职位',
    'Salary Slip': '工资单', 'Salary Slips': '工资单',
    'Leave Application': '请假申请', 'Attendance': '考勤',
    'Expense Claim': '费用报销', 'HR Settings': '人力资源设置',
    'Full-time': '全职', 'Part-time': '兼职', 'HR': '人力资源',
    'Payroll': '工资单', 'Shift': '班次', 'Shifts': '班次',
    'Leave Type': '请假类型', 'Leave Types': '请假类型',
    'Holiday List': '假日列表', 'Appraisal': '考核',

    # ======== 质量 ========
    'Quality': '质量', 'Inspection': '检验', 'Defect': '缺陷',
    'Non-conformance': '不合格', 'Quality Goal': '质量目标',
    'Quality Procedure': '质量程序', 'Review Quality Settings': '检查质量设置',

    # ======== 网站/门户 ========
    'Website': '网站', 'Web Page': '网页', 'Web Pages': '网页',
    'Blog Post': '博客文章', 'Blog Posts': '博客文章',
    'Contact Us': '联系我们', 'About Us': '关于我们',
    'Terms of Use': '使用条款', 'Privacy Policy': '隐私政策',

    # ======== 自定义 ========
    'Customize Form': '自定义表单', 'Customize Field': '自定义字段',
    'Customize List': '自定义列表', 'Property Setter': '属性设置器',
    'Client Script': '客户端脚本', 'Server Script': '服务端脚本',
    'API Key': 'API 密钥', 'API Secret': 'API 密钥',
    'Data Import': '数据导入', 'Data Export': '数据导出',
    'Backup': '备份', 'Restore': '还原',

    # ======== 状态值 ========
    'Draft': '草稿', 'Submitted': '已提交', 'Cancelled': '已取消',
    'Approved': '已批准', 'Rejected': '已拒绝', 'Closed': '已关闭',
    'Completed': '已完成', 'Pending': '待处理', 'Processing': '处理中',
    'Failed': '失败', 'Active': '有效', 'Inactive': '无效',
    'Enabled': '已启用', 'Disabled': '已禁abled', 'Locked': '已锁定',
    'Archived': '已归档', 'Expired': '已过期', 'Overdue': '逾期',
    'Paid': '已付款', 'Unpaid': '未付款', 'Partly Paid': '部分付款',
    'To Bill': '待开票', 'To Deliver': '待发货', 'To Receive': '待收货',
    'In Transit': '运输中', 'Returned': '已退回', 'On Hold': '暂停',
    'Not Started': '未开始', 'In Progress': '进行中', 'Waiting': '等待中',
    'Open': '打开', 'Resolved': '已解决', 'Success': '成功',
    'Error': '错误', 'Warning': '警告', 'Info': '信息',

    # ======== 单位 ========
    'Nos': '个', 'Set': '套', 'Piece': '件', 'Pack': '包',
    'Box': '箱', 'Carton': '箱', 'Litre': '升', 'Kg': '千克',
    'Gram': '克', 'Ton': '吨', 'Meter': '米', 'Centimeter': '厘米',
    'Millimeter': '毫米', 'Square Meter': '平方米', 'Cubic Meter': '立方米',
    'Hour': '小时', 'Minute': '分钟', 'Second': '秒', 'Day': '天',
    'Week': '周', 'Month': '月', 'Quarter': '季度', 'Year': '年',

    # ======== 常见短语 ========
    'No': '无', 'All': '所有', 'Any': '任何', 'Each': '每个',
    'Other': '其他', 'New': '新建', 'Old': '旧', 'First': '第一',
    'Last': '最后一个', 'Current': '当前', 'Default': '默认',
    'Custom': '自定义', 'Standard': '标准', 'Total': '总计',
    'Subtotal': '小计', 'Grand Total': '总计', 'Net Total': '净额',
    'Tax Amount': '税额', 'Discount Amount': '折扣额',
    'Advance Payment': '预付款', 'Outstanding Amount': '未结金额',
    'Paid Amount': '已付金额', 'Unpaid Amount': '未付金额',
    'Available Quantity': '可用数量', 'Reserved Quantity': '预留数量',
    'Actual Quantity': '实际数量', 'Planned Quantity': '计划数量',
    'Ordered Quantity': '订购数量', 'Received Quantity': '接收数量',
    'Delivered Quantity': '发货数量', 'Returned Quantity': '退货数量',
    'Opening Balance': '期初余额', 'Closing Balance': '期末余额',
    'Per Unit': '每单位', 'Once': '一次', 'Daily': '每日',
    'Weekly': '每周', 'Monthly': '每月', 'Quarterly': '每季度',
    'Yearly': '每年', 'Annually': '每年',
    'Today': '今天', 'Yesterday': '昨天', 'Tomorrow': '明天',
    'This Week': '本周', 'This Month': '本月', 'This Year': '今年',
    'Last Week': '上周', 'Last Month': '上月', 'Last Quarter': '上季',
    'Last Year': '去年', 'This Quarter': '本季',
    'To Date': '至今', 'Select All': '全选', 'Deselect All': '取消全选',

    # ======== 常见 UI 文案 ========
    'Loading...': '加载中...', 'Please wait': '请稍候',
    'No data available': '暂无数据', 'No records found': '未找到记录',
    'Are you sure you want': '确定要', 'This action cannot be undone': '此操作无法撤销',
    'Successfully': '成功', 'Updated Successfully': '更新成功',
    'Created Successfully': '创建成功', 'Deleted Successfully': '删除成功',
    'Error': '错误', 'Warning': '警告', 'Confirmation': '确认',
    'Invalid': '无效', 'Required': '必填', 'Optional': '选填',
    'Not allowed': '不允许', 'Permission denied': '权限不足',
    'Not permitted': '不允许', 'Access denied': '访问被拒绝',
    'Page not found': '页面未找到', 'File not found': '文件未找到',
    'Record not found': '记录未找到', 'Items not found': '未找到物料',
    'No changes to sync': '没有变更需要同步',
    'No Images': '暂无图片', 'No results': '无结果',
    'Show more': '显示更多', 'Show less': '显示更少',
    'Show Full Form?': '显示完整表单？',
    'Collapse': '折叠', 'Expand': '展开',
    'Drag to reorder': '拖动以重新排序',
    'Click to add': '点击添加', 'Click to edit': '点击编辑',
    'Click to remove': '点击移除', 'Add Row': '添加行',
    'Remove Row': '删除行', 'Add another': '再添加一个',
    'Upload an image': '上传图片', 'Choose File': '选择文件',
    'Browse': '浏览', 'Drop files here': '将文件拖放到此处',
    'or click to upload': '或点击上传',
    'Search...': '搜索...', 'Type to search': '输入以搜索',
    'Filter': '筛选', 'Sort': '排序', 'Group by': '分组依据',
    'Order by': '排序依据', 'Ascending': '升序', 'Descending': '降序',
    'Reorder': '重新排序', 'Resize': '调整大小', 'Maximize': '最大化',
    'Minimize': '最小ize', 'Fullscreen': '全屏', 'Exit Fullscreen': '退出全屏',
    'Print View': '打印视图', 'PDF View': 'PDF 视图',
    'Export as CSV': '导出为 CSV', 'Export as Excel': '导出为 Excel',
    'Export as PDF': '导出为 PDF',
    'Copy': '复制', 'Cut': '剪切', 'Paste': '粘贴',
    'Undo': '撤销', 'Redo': '重做', 'Find': '查找',
    'Replace': '替换', 'Select All': '全选',
    'Bold': '粗体', 'Italic': '斜体', 'Underline': '下划线',
    'Strikethrough': '删除线', 'Text Color': '文字颜色',
    'Background Color': '背景颜色', 'Align Left': '左对齐',
    'Align Center': '居中对齐', 'Align Right': '右对齐',
    'Justify': '两端对齐', 'Bullet List': '项目符号列表',
    'Numbered List': '编号列表', 'Indent': '增加缩进',
    'Outdent': '减少缩进', 'Insert Link': '插入链接',
    'Insert Image': '插入图片', 'Insert Table': '插入表格',
    'Code Block': '代码块', 'Quote': '引用',
    'Heading 1': '标题1', 'Heading 2': '标题2', 'Heading 3': '标题3',
    'Paragraph': '段落', 'Divider': '分隔线',
    'Login': '登录', 'Logout': '登出', 'Sign in': '登录',
    'Sign out': '登出', 'Register': '注册', 'Sign Up': '注册',
    'Forgot Password': '忘记密码', 'Reset Password': '重置密码',
    'Change Password': '修改密码', 'Profile': '个人资料',
    'My Account': '我的账户', 'Preferences': '偏好设置',
    'Language': '语言', 'Timezone': '时区', 'Date Format': '日期格式',
    'Time Format': '时间格式', 'Country': '国家', 'Currency Symbol': '货币符号',
    'First Day of Week': '每周起始日', 'Start of Week': '一周开始',
    'User Image': '用户头像', 'Full Name': '全名',
    'Display Name': '显示名', 'Username': '用户名',
    'Email Address': '邮箱地址', 'Mobile No': '手机号',
    'Phone Number': '电话号码', 'Bio': '简介',
    'New Password': '新密码', 'Confirm Password': '确认密码',
    'Current Password': '当前密码',
    'Email is required to create a user': '创建用户必须填写邮箱',

    # ======== 表单字段常见标签 ========
    'Title': '标题', 'Subject': '主题', 'Body': '正文',
    'Content': '内容', 'Message': '消息', 'From': '发件人',
    'To': '收件人', 'CC': '抄送', 'BCC': '密送',
    'Reply To': '回复至', 'Attachments': '附件',
    'Priority': '优先级', 'High': '高', 'Medium': '中', 'Low': '低',
    'Critical': '紧急', 'Urgent': '紧急', 'Normal': '普通',
    'Owner': '负责人', 'Assigned To': '指派给',
    'Created By': '创建者', 'Modified By': '修改者',
    'Creation Date': '创建日期', 'Modification Date': '修改日期',
    'Start Date': '开始日期', 'End Date': '结束日期',
    'Due Date': '截止日期', 'Expected Date': '预期日期',
    'Transaction Date': '交易日期', 'Posting Date': '过账日期',
    'Clearance Date': '结算日期', 'Payment Date': '付款日期',
    'Maturity Date': '到期日', 'Expiry Date': '过期日',
    'Effective From': '生效自', 'Valid Until': '有效期至',
    'From Date': '起始日期', 'To Date': '截止日期',
    'Period Start Date': '期间开始日期', 'Period End Date': '期间结束日期',
    'Fiscal Year Start': '财年开始', 'Fiscal Year End': '财年结束',
    'Reference': '参考', 'Reference No': '参考编号',
    'Reference Date': '参考日期', 'Reference Type': '参考类型',
    'Voucher Type': '凭证类型', 'Voucher No': '凭证编号',
    'Series': '编号系列', 'Naming Series': '命名系列',
    'Auto Repeat': '自动重复', 'Repeat On': '重复于',
    'Repeat Every': '每隔', 'Notify': '通知',
    'Send Notification': '发送通知', 'Notify By': '通知方式',
    'Recipients': '收件人', 'Recipient': '收件人',
    'Sender': '发件人', 'Sender Email': '发件人邮箱',
    'Reply To Email': '回复邮箱', 'Template': '模板',
    'Subject Template': '主题模板', 'Body Template': '正文模板',
    'Print Format': '打印格式', 'Print Templates': '打印格式',
    'Default Print Format': '默认打印格式',
    'Letter Head': '信头', 'Letter Heads': '信头',
    'Enable Print': '启用打印', 'Allow Print': '允许打印',
    'Auto Email': '自动邮件', 'Auto Email After': '之后自动邮件',
    'Preview': '预览', 'Download PDF': '下载 PDF',
    'Send Email': '发送邮件', 'Print Document': '打印文档',
    'Email Document': '通过邮件发送文档',
    'Landscape': '横向', 'Portrait': '纵向',
    'Page Size': '页面大小', 'A4': 'A4', 'Letter': 'Letter',
    'Legal': 'Legal', 'Margins': '边距',
    'Top Margin': '上边距', 'Bottom Margin': '下边距',
    'Left Margin': '左边距', 'Right Margin': '右边距',
    'Header': '页眉', 'Footer': '页脚',
    'Page Header': '页眉', 'Page Footer': '页脚',
    'Columns': '列', 'Rows': '行', 'Column Width': '列宽',
    'Row Height': '行高', 'Freeze Column': '冻结列',
    'Freeze Row': '冻结行', 'Group': '分组',
    'Subtotal Row': '小计行', 'Total Row': '合计行',
    'Grand Total Row': '总计行', 'Average Row': '平均行',
    'Count Row': '计数行', 'Min Row': '最小值行',
    'Max Row': '最大值行', 'Chart': '图表',
    'Bar Chart': '柱状图', 'Line Chart': '折线图',
    'Pie Chart': '饼图', 'Donut Chart': '环形图',
    'Area Chart': '面积图', 'Scatter Chart': '散点图',
    'Heatmap': '热力图', 'Gauge': '仪表盘',
    'Table': '表格', 'Pivot Table': '透视表',
    'Tree': '树形图', 'Calendar View': '日历视图',
    'Kanban Board': '看板', 'Timeline': '时间线',
    'Gantt Chart': '甘特图', 'Map': '地图',
    'Image Gallery': '图片画廊', 'File List': '文件列表',
    'Dashboard Chart': '仪表板图表', 'Report': '报表',
    'Scorecard': '记分卡', 'KPI': '关键指标',
    'Target': '目标', 'Actual': '实际', 'Variance': '差异',
    'Variance %': '差异%', 'Progress': '进度',
    'Completion': '完成度', 'Achievement': '达成率',
    'Performance': '表现', 'Rating': '评分',
    'Star Rating': '星级评分', 'Thumbs Up': '点赞',
    'Thumbs Down': '踩', 'Like': '喜欢', 'Dislike': '不喜欢',
    'Emoji': '表情符号', 'Reaction': '反应',
    'Comment': '评论', 'Comments': '评论',
    'Reply': '回复', 'Thread': '话题',
    'Mention': '提及', 'Hashtag': '话题标签',
    'Tag': '标签', 'Tags': '标签', 'Category': '分类',
    'Categories': '分类', 'Folder': '文件夹', 'Folders': '文件夹',
    'File': '文件', 'Files': '文件', 'Document': '文档',
    'Documents': '文档', 'Version': '版本', 'Versions': '版本',
    'History': '历史记录', 'Activity': '活动日志',
    'Recent': '最近', 'Favorites': '收藏夹',
    'Bookmarks': '书签', 'Pinned': '已固定',
    'Archived': '已归档', 'Trashed': '回收站',
    'Restore': '还原', 'Delete Permanently': '永久删除',
    'Empty Trash': '清空回收站', 'Trash': '回收站',
    'Move To': '移动到', 'Copy To': '复制到',
    'Rename': '重命名', 'Duplicate': '复制',
    'Make a Copy': '制作副本', 'Share': '分享',
    'Share Link': '分享链接', 'Public Link': '公开链接',
    'Private': '私有', 'Public': '公开',
    'Visibility': '可见性', 'Read Only': '只读',
    'Hidden': '隐藏', 'Visible': '可见',
    'Required': '必填', 'Optional': '选填',
    'Read': '读取', 'Write': '写入', 'Create': '创建',
    'Delete': '删除', 'Submit': '提交', 'Cancel': '取消',
    'Amend': '修正', 'Export': '导出', 'Import': '导入',
    'Report': '报表', 'Print': '打印', 'Email': '邮件',
    'Share': '分享', 'If Owner': '如果是所有者',
    'User': '用户', 'Everyone': '所有人',
    'System Manager': '系统管理员', 'Administrator': '管理员',
    'Guest': '访客', 'All': '所有',

    # ======== 更多业务术语 ========
    'Advance Payment': '预付款', 'Paid Amount': '已付金额',
    'Outstanding Amount': '未结金额', 'Difference Amount': '差额',
    'Write Off Amount': '核销金额', 'Adjustment Amount': '调整金额',
    'Rounding Adjustment': '四舍五入调整', 'Change Amount': '找零',
    'Base Amount': '基础金额', 'Taxed Amount': '含税金额',
    'Net Amount': '净额', 'Gross Amount': '总额',
    'Unit Price': '单价', 'Valuation Rate': '估值率',
    'Cost Rate': '成本价', 'Selling Rate': '售价',
    'Buying Rate': '采购价', 'Standard Rate': '标准价格',
    'Wholesale Rate': '批发价', 'Retail Price': '零售价',
    'Discount Percentage': '折扣率', 'Tax Rate': '税率',
    'Exchange Rate': '汇率', 'Price List Rate': '价格表价格',
    'Currency Exchange Rate': '货币汇率',
    'Base Currency': '基础货币', 'Company Currency': '公司货币',
    'Foreign Currency': '外币', 'Local Currency': '本地货币',
    'Billing Currency': '结算货币', 'Transaction Currency': '交易货币',
    'Price List': '价格表', 'Price Lists': '价格表',
    'Pricing Rule': '价格规则', 'Pricing Rules': '价格规则',
    'Discount Rule': '折扣规则', 'Tax Rule': '税务规则',
    'Tax Category': '税分类', 'Tax Template': '税模板',
    'Item Tax Template': '物料税模板',
    'Cost Center': '成本中心', 'Cost Centers': '成本中心',
    'Warehouse': '仓库', 'Warehouses': '仓库',
    'Company': '公司', 'Companies': '公司',
    'Branch': '分公司', 'Branches': '分公司',
    'Division': '事业部', 'Divisions': '事业部',
    'Department': '部门', 'Departments': '部门',
    'Designation': '职位', 'Designations': '职位',
    'Employee': '员工', 'Employees': '员工',
    'Employee Grade': '员工等级', 'Employee Group': '员工组',
    'Salary Structure': '薪资结构', 'Salary Slip': '工资单',
    'Salary Component': '薪资组成', 'Earning': '收入',
    'Deduction': '扣除', 'Benefit': '福利',
    'Leave Type': '请假类型', 'Leave Policy': '请假政策',
    'Holiday List': '假日列表', 'Shift Type': '班次类型',
    'Attendance Status': '考勤状态', 'Checkin': '签到',
    'Checkout': '签退', 'Half Day': '半天',
    'Full Day': '全天', 'On Leave': '请假',
    'Absent': '缺勤', 'Present': '出勤',
    'Late': '迟到', 'Early Exit': '早退',
    'Overtime': '加班', 'Work from Home': '居家办公',
    'Customer': '客户', 'Customers': '客户',
    'Customer Group': '客户组', 'Customer Groups': '客户组',
    'Territory': '地区', 'Territories': '地区',
    'Sales Person': '销售人员', 'Sales Persons': '销售人员',
    'Sales Partner': '销售伙伴', 'Sales Partners': '销售伙伴',
    'Contact': '联系人', 'Contacts': '联系人',
    'Contact Email': '联系人邮箱', 'Contact Mobile': '联系人手机',
    'Contact Phone': '联系人电话', 'Primary Contact': '主要联系人',
    'Billing Address': '账单地址', 'Shipping Address': '发货地址',
    'Office Address': '办公地址', 'Personal Address': '个人地址',
    'Permanent Address': '永久地址', 'Temporary Address': '临时地址',
    'Address Line 1': '地址行1', 'Address Line 2': '地址行2',
    'City': '城市', 'County': '县/区',
    'State / Province': '省/州', 'Country': '国家',
    'Postal Code': '邮政编码', 'Pincode': '邮编',
    'Phone': '电话', 'Mobile': '手机',
    'Fax': '传真', 'Email': '邮箱',
    'Website': '网站', 'LinkedIn': '领英',
    'Supplier': '供应商', 'Suppliers': '供应商',
    'Supplier Group': '供应商组', 'Supplier Groups': '供应商组',
    'Supplier Type': '供应商类型', 'Is Supplier': '是否为供应商',
    'Is Customer': '是否为客户', 'Is Employee': '是否为员工',
    'Is Sales Partner': '是否为销售伙伴',
    'Lead Source': '线索来源', 'Campaign Name': '活动名称',
    'Opportunity Type': '商机类型', 'Deal Value': '交易价值',
    'Probability %': '概率%', 'Expected Closing': '预期成交日',
    'Quotation': '报价单', 'Quotations': '报价单',
    'Sales Order': '销售订单', 'Sales Orders': '销售订单',
    'Delivery Note': '送货单', 'Delivery Notes': '送货单',
    'Sales Invoice': '销售发票', 'Sales Invoices': '销售发票',
    'POS Invoice': 'POS 发票', 'Credit Note': '贷项通知单',
    'Debit Note': '借项通知单',
    'Purchase Order': '采购订单', 'Purchase Orders': '采购订单',
    'Purchase Invoice': '采购发票', 'Purchase Invoices': '采购发票',
    'Purchase Receipt': '采购入库', 'Purchase Receipts': '采购入库',
    'Purchase Quotation': '采购报价单',
    'Supplier Quotation': '供应商报价',
    'Request for Quotation': '询价单',
    'Subcontracting Order': '委外订单',
    'Subcontracting Orders': '委外订单',
    'Subcontracting Receipt': '委外收货',
    'Material Request': '物料需求', 'Material Requests': '物料需求',
    'Material Issue': '物料发出', 'Material Transfer': '物料调拨',
    'Stock Entry': '库存分录', 'Stock Entries': '库存分录',
    'Stock Reconciliation': '库存调整',
    'Stock Projection': '库存预测',
    'Batch': '批次', 'Batches': '批次',
    'Serial Number': '序列号', 'Serial Numbers': '序列号',
    'Barcode': '条形码', 'Barcodes': '条形码',
    'Package': '包装', 'Packages': '包装',
    'UOM': '单位', 'UOMs': '单位',
    'Item': '物料', 'Items': '物料',
    'Item Group': '物料组', 'Item Groups': '物料组',
    'Item Variant': '物料变体', 'Item Variants': '物料变体',
    'Item Attribute': '物料属性', 'Item Attributes': '物料属性',
    'Brand': '品牌', 'Brands': '品牌',
    'Manufacturer': '制造商', 'Manufacturers': '制造商',
    'Default Supplier': '默认供应商',
    'Reorder Level': '再订购水平', 'Safety Stock': '安全库存',
    'Lead Time Days': '提前期(天)',
    'Min Order Qty': '最小订购量',
    'Warehouse': '仓库', 'Warehouses': '仓库',
    'Warehouse Type': '仓库类型', 'Warehouse Types': '仓库类型',
    'Account': '科目', 'Accounts': '科目',
    'Account Type': '科目类型', 'Account Types': '科目类型',
    'Parent Account': '父科目', 'Root Type': '根类型',
    'Is Group': '是否为组', 'Report Type': '报表类型',
    'Balance': '余额', 'Balance Must Be': '余额方向',
    'Debit or Credit': '借方或贷方',
    'Bank Account': '银行账户', 'Bank Accounts': '银行账户',
    'Cash Account': '现金账户', 'Check Account': '支票账户',
    'Credit Card Account': '信用卡账户',
    'Loan Account': '贷款账户', 'Tax Account': '税金科目',
    'Expense Account': '费用科目', 'Income Account': '收入科目',
    'Asset Account': '资产科目', 'Liability Account': '负债科目',
    'Equity Account': '权益科目', 'Cost Center': '成本中心',
    'Budget': '预算', 'Budgets': '预算',
    'Fiscal Year': '财年', 'Fiscal Years': '财年',
    'Period': '会计期间', 'Periods': '会计期间',
    'Journal Entry': '日记账分录', 'Journal Entries': '日记账分录',
    'Payment Entry': '付款分录', 'Payment Entries': '付款分录',
    'Mode of Payment': '付款方式', 'Modes of Payment': '付款方式',
    'Payment Type': '付款类型', 'Payment Types': '付款类型',
    'Party Type': '往来单位类型', 'Party': '往来单位',
    'Party Name': '往来单位名称',
    'Reference No': '参考编号', 'Reference Date': '参考日期',
    'Clearance Date': '结算日期', 'Bank': '银行',
    'Cheque No': '支票号码', 'Cheque Date': '支票日期',
    'Billed Amount': '开票金额', 'Outstanding Amount': '未结金额',
    'Allocated Amount': '分配金额', 'Unallocated Amount': '未分配金额',
    'Work Order': '工单', 'Work Orders': '工单',
    'Production Plan': '生产计划', 'Production Plans': '生产计划',
    'BOM': '物料清单', 'BOMs': '物料清单',
    'Bill of Materials': '物料清单',
    'Operation': '工序', 'Operations': '工序',
    'Workstation': '工作站', 'Workstations': '工作站',
    'Workstation Type': '工作站类型',
    'Routing': '工艺路线', 'Routings': '工艺路线',
    'Job Card': '作业卡', 'Job Cards': '作业卡',
    'Timesheet': '工时表', 'Timesheets': '工时表',
    'Time Log': '工时记录', 'Time Logs': '工时记录',
    'Quality Inspection': '质检', 'Quality Inspections': '质检',
    'Inspection': '检验', 'Inspections': '检验',
    'Defect Size': '缺陷尺寸', 'Acceptance Value': '接受值',
    'Specification': '规格', 'Specifications': '规格',
    'Quality Goal': '质量目标', 'Quality Goals': '质量目标',
    'Project': '项目', 'Projects': '项目',
    'Task': '任务', 'Tasks': '任务',
    'Milestone': '里程碑', 'Milestones': '里程碑',
    'Project Type': '项目类型', 'Project Types': '项目类型',
    'Status': '状态', 'Priority': '优先级',
    'Expected Start Date': '预期开始日期',
    'Expected End Date': '预期结束日期',
    'Actual Start Date': '实际开始日期',
    'Actual End Date': '实际结束日期',
    'Progress': '进度', '% Complete': '完成百分比',
    'Total Cost': '总成本', 'Total Revenue': '总收入',
    'Gross Margin': '毛利率', 'Net Margin': '净利率',
    'ROI': '投资回报率', 'NPV': '净现值',
    'IRR': '内部收益率', 'Payback Period': '投资回收期',
}

# ============================================================
# 正则模式规则（从具体到一般排列）
# ============================================================
PATTERN_RULES = [
    # Getting Started 步骤
    (r'^Create (\w[\w\s]*?)$', lambda m: f'新建{translate_term(m.group(1))}'),
    (r'^View (\w[\w\s]*?)$', lambda m: f'查看{translate_term(m.group(1))}'),
    (r'^Review (\w[\w\s]*?)$', lambda m: f'检查{translate_term(m.group(1))}'),
    # Setup 模式
    (r'^(\w[\w\s]*?) Setup$', lambda m: f'{translate_term(m.group(1).strip())}设置'),
    # Summary 模式
    (r'^(\w[\w\s]*?) Summary$', lambda m: f'{translate_term(m.group(1).strip())}汇总'),
    # Analysis 模式
    (r'^(\w[\w\s]*?) Analysis$', lambda m: f'{translate_term(m.group(1).strip())}分析'),
    # Settings 模式
    (r'^(\w[\w\s]*?) Settings$', lambda m: f'{translate_term(m.group(1).strip())}设置'),
    # Trends 模式
    (r'^(\w[\w\s]*?) Trends$', lambda m: f'{translate_term(m.group(1).strip())}趋势'),
    # Count 模式
    (r'^(\w[\w\s]*?) Count$', lambda m: f'{translate_term(m.group(1).strip())}数量'),
    # Amount 模式
    (r'^(\w[\w\s]*?) Amount$', lambda m: f'{translate_term(m.group(1).strip())}金额'),
    # List 模式
    (r'^(\w[\w\s]*?) List$', lambda m: f'{translate_term(m.group(1).strip())}列表'),
    # 进度模式
    (r'^(\d+)/(\d+) steps completed$', lambda m: f'{m.group(1)}/{m.group(2)} 步骤已完成'),
    (r'^(\d+)% completed$', lambda m: f'{m.group(1)}% 完成'),
    # 空状态文案
    (r"^You haven't created a (.+?)( yet)?$", lambda m: f'您尚未创建{translate_term(m.group(1))}'),
    (r'^Create your first (.+)$', lambda m: f'创建您的第一个{translate_term(m.group(1))}'),
    # 常见前缀
    (r'^Select (\w[\w\s]*?)$', lambda m: f'选择{translate_term(m.group(1))}'),
    (r'^Enable (\w[\w\s]*?)$', lambda m: f'启用{translate_term(m.group(1))}'),
    (r'^Disable (\w[\w\s]*?)$', lambda m: f'禁用{translate_term(m.group(1))}'),
    (r'^Show (\w[\w\s]*?)$', lambda m: f'显示{translate_term(m.group(1))}'),
    (r'^Hide (\w[\w\s]*?)$', lambda m: f'隐藏{translate_term(m.group(1))}'),
    (r'^Allow (\w[\w\s]*?)$', lambda m: f'允许{translate_term(m.group(1))}'),
    (r'^Add (\w[\w\s]*?)$', lambda m: f'添加{translate_term(m.group(1))}'),
    (r'^Remove (\w[\w\s]*?)$', lambda m: f'移除{translate_term(m.group(1))}'),
    (r'^Get (\w[\w\s]*?)$', lambda m: f'获取{translate_term(m.group(1))}'),
    (r'^Set (\w[\w\s]*?)$', lambda m: f'设置{translate_term(m.group(1))}'),
    (r'^Make (\w[\w\s]*?)$', lambda m: f'设为{translate_term(m.group(1))}'),
    (r'^Use (\w[\w\s]*?)$', lambda m: f'使用{translate_term(m.group(1))}'),
    (r'^Index (\w[\w\s]*?)$', lambda m: f'索引{translate_term(m.group(1))}'),
    (r'^Rebuild (\w[\w\s]*?)$', lambda m: f'重建{translate_term(m.group(1))}'),
    (r'^Reset (\w[\w\s]*?)$', lambda m: f'重置{translate_term(m.group(1))}'),
    (r'^Clear (\w[\w\s]*?)$', lambda m: f'清除{translate_term(m.group(1))}'),
    # 成功/失败消息
    (r'^Successfully (.+)$', lambda m: f'{m.group(1)}成功'),
    (r'^(\w[\w\s]*?) Successfully$', lambda m: f'{translate_term(m.group(1).strip())}成功'),
    (r'^Cannot (.+)$', lambda m: f'无法{m.group(1)}'),
    (r'^(.+)? not found\.?$', lambda m: f'未找到{(translate_term(m.group(1)) if m.group(1) else "")}'),
    (r'^No (.+?) found\.?$', lambda m: f'未找到{translate_term(m.group(1))}'),
    (r'^Invalid (.+)$', lambda m: f'无效的{translate_term(m.group(1))}'),
    (r'^(.+)? is required\.?$', lambda m: f'{(translate_term(m.group(1)) if m.group(1) else "")}为必填项'),
    (r'^Are you sure you want to (.+)\??$', lambda m: f'确定要{m.group(1)}吗？'),
    (r'^Do you want to (.+)\??$', lambda m: f'是否要{m.group(1)}？'),
    (r'^Please (.+)$', lambda m: f'请{m.group(1)}'),
    # 数量相关
    (r'^(\d+) row selected$', lambda m: f'已选择 {m.group(1)} 行'),
    (r'^(\d+) records?', lambda m: f'{m.group(1)} 条记录'),
    (r'^Deleting (.+?)\.\.\.$', lambda m: f'正在删除{translate_term(m.group(1))}...'),
    (r'^Creating (.+?)\.\.\.$', lambda m: f'正在创建{translate_term(m.group(1))}...'),
    (r'^Updating (.+?)\.\.\.$', lambda m: f'正在更新{translate_term(m.group(1))}...'),
    (r'^(\w[\w\s]*?) disabled\.?$', lambda m: f'{translate_term(m.group(1).strip())}已禁用'),
    (r'^(\w[\w\s]*?) enabled\.?$', lambda m: f'{translate_term(m.group(1).strip())}已启用'),
]


def translate_term(text):
    """尝试翻译单个术语"""
    if not text or not text.strip():
        return None
    
    text_stripped = text.strip()
    
    # 1. 精确匹配
    if text_stripped in TERM_MAP:
        return TERM_MAP[text_stripped]
    
    # 2. 大小写不敏感匹配
    text_lower = text_stripped.lower()
    for k, v in TERM_MAP.items():
        if k.lower() == text_lower:
            return v
    
    # 3. 模式匹配
    for pattern, replacement in PATTERN_RULES:
        match = re.match(pattern, text_stripped)
        if match:
            try:
                result = replacement(match)
                if result and result != text_stripped:
                    return result
            except Exception:
                pass
    
    return None


def fill_po_file(po_path, output_path):
    """填充 .po 文件中的空翻译"""
    po = polib.pofile(po_path)
    
    stats = {'total': len(po), 'empty': 0, 'filled': 0, 'skipped': 0}
    
    for entry in po:
        if not entry.msgstr or entry.msgstr.strip() == '':
            stats['empty'] += 1
            
            # 跳过复数形式
            if entry.msgid_plural:
                stats['skipped'] += 1
                continue
            
            # 尝试翻译
            translated = translate_term(entry.msgid)
            
            if translated is not None and translated != '':
                entry.msgstr = translated
                stats['filled'] += 1
            else:
                stats['skipped'] += 1
    
    po.save(output_path)
    
    return stats


def generate_sql_from_po(po_path, lang='zh', sql_path=None):
    """从 .po 文件生成 SQL"""
    po = polib.pofile(po_path)
    
    if sql_path is None:
        sql_path = po_path.replace('.po', '_filled.sql')
    
    lines = []
    lines.append(f'-- 从 {os.path.basename(po_path)} 生成的翻译')
    lines.append(f'-- 语言: {lang}')
    lines.append('')
    
    count = 0
    for entry in po:
        if entry.msgstr and entry.msgstr.strip():
            source = entry.msgid.replace("'", "\\'")
            trans = entry.msgstr.replace("'", "\\'")
            
            lines.append(
                f"INSERT INTO tabTranslation (name, language, source_text, translated_text) "
                f"VALUES (UUID(), '{lang}', '{source}', '{trans}') "
                f"ON DUPLICATE KEY UPDATE translated_text=VALUES(translated_text);"
            )
            count += 1
    
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    
    return count


def generate_extra_translations_sql(output_path):
    """生成额外前端硬编码字符串的翻译 SQL"""
    extra_terms = [
        # 截图中出现的核心未翻译词
        ('Getting Started', '入门指南'),
        ('List View', '列表视图'),
        ('Saved Filters', '已保存筛选'),
        ('Skip All', '全部跳过'),
        ('Your Shortcuts', '快捷方式'),
        ('Reports & Masters', '报表与主数据'),
        ('Last Year', '去年'),
        ('Last synced', '最后同步'),
        ('0% completed', '0% 完成'),
        ("You haven't created", '您尚未创建'),
        ('Create your first', '创建您的第一个'),
        ('yet', ''),
        ('Filters', '筛选器'),
        ('Created', '创建于'),
        ('Notification', '通知'),
        
        # Getting Started 相关
        ('Selling Setup', '销售设置'),
        ('Buying Setup', '采购设置'),
        ('Manufacturing Setup', '制造设置'),
        ('Project Setup', '项目设置'),
        ('HR Setup', '人力资源设置'),
        ('Quality Setup', '质量设置'),
        ('Asset Setup', '资产管理设置'),
        ('IT Setup', 'IT 设置'),
        ('CRM Setup', 'CRM 设置'),
        ('Accounts Setup', '财务设置'),
        ('Stock Setup', '库存设置'),
        ('Website Setup', '网站设置'),
        ('Integration Setup', '集成设置'),
        ('Customization Setup', '自定义设置'),
        
        # Getting Started 步骤名称
        ('Create Customer', '新建客户'),
        ('Create Item', '新建物料'),
        ('Create Sales Invoice', '新建销售发票'),
        ('Create Sales Order', '新建销售订单'),
        ('View Sales Order Analysis', '查看销售订单分析'),
        ('Review Selling Settings', '检查销售设置'),
        ('Create supplier', '新建供应商'),
        ('Create Purchase Invoice', '新建采购发票'),
        ('Create Purchase Order', '新建采购订单'),
        ('View Purchase Order Analysis', '查看采购订单分析'),
        ('Review Buying Settings', '检查采购设置'),
        ('Create Raw Material', '新建原材料'),
        ('Create Finished Good', '新建成品'),
        ('Create Operation', '新建工序'),
        ('Create Bill of Materials', '新建物料清单'),
        ('Create Work Order', '新建工单'),
        ('View Work Order Summary', '查看工单汇总'),
        ('Review Manufacturing Settings', '检查制造设置'),
        ('Create Project', '新建项目'),
        ('Create Task', '新建任务'),
        ('View Project Summary', '查看项目汇总'),
        ('Review Project Settings', '检查项目设置'),
        ('Create Employee', '新建员工'),
        ('Create Department', '新建部门'),
        ('Create Holiday List', '新建假日列表'),
        ('Create Leave Type', '新建请假类型'),
        ('Review HR Settings', '检查人力资源设置'),
        ('Create Asset Category', '新建资产类别'),
        ('Create Asset', '新建资产'),
        ('Review Asset Settings', '检查资产管理设置'),
        ('Create Quality Goal', '新建质量目标'),
        ('Create Inspection', '新建检验'),
        ('Review Quality Settings', '检查质量设置'),
        ('Create Website Page', '新建网页'),
        ('Create Blog Post', '新建博客文章'),
        ('Review Website Settings', '检查网站设置'),
        ('Configure Email', '配置邮件'),
        ('Configure Integration', '配置集成'),
        ('Review Integration Settings', '检查集成设置'),
        (' Customize Form', '自定义表单'),
        ('Create Custom Field', '新建自定义字段'),
        ('Create Custom Role', '新建自定义角色'),
        ('Create Print Format', '新建打印格式'),
        ('Review Customization Settings', '检查自定义设置'),
        
        # Workspace 卡片标题
        ('Purchase Orders Count', '采购订单数量'),
        ('Total Purchase Amount', '采购总金额'),
        ('WIP Work Orders', '在制工单'),
        ('打开工作订单', '打开工单'),
        ('生产的产品数量', '产品产量'),
        ('采购订单趋势', '采购订单趋势'),
        ('Items & Pricing', '物料与定价'),
        ('物料需求', '物料需求'),
        ('采购订单', '采购订单'),
        ('采购发票', '采购发票'),
        ('询价', '询价'),
        ('供应商报价', '供应商报价'),
        ('商品价格', '商品价格'),
        ('价格表', '价格表'),
        ('产品包', '产品包'),
        ('项目群组', '项目群组'),
        ('物料列表', '物料列表'),
        ('物料', '物料'),
        ('工作指示', '作业指示'),
        ('生产计划', '生产计划'),
        ('存货分录', '库存分录'),
        ('Job Card', '作业卡'),
        ('Workstation Type', '工作站类型'),
        ('Workstation', '工作站'),
        ('生产', '生产'),
        ('采购', '采购'),
        ('报价', '报价'),
        ('销售', '销售'),
        
        # 其他常见前端词汇
        ('Getting Started', '入门指南'),
        ('Advanced Filters', '高级筛选'),
        ('Save Filter', '保存筛选'),
        ('Clear Filters', '清除筛选'),
        ('Sort By', '排序方式'),
        ('Group By', '分组方式'),
        ('PerPage', '每页'),
        ('of', '/'),
        ('Showing', '显示'),
        ('to', '至'),
        ('entries', '条'),
        ('No data available.', '暂无数据。'),
        ('Showing 0 to 0 of 0 entries', '显示 0 到 0 条，共 0 条'),
        ('Processing...', '处理中...'),
        ('Loading...', '加载中...'),
        ('Please wait...', '请稍候...'),
        ('Searching...', '搜索中...'),
        ('No matching records found', '未找到匹配记录'),
        ('No data available in table', '表中暂无数据'),
        ('Copy to clipboard', '复制到剪贴板'),
        ('Print', '打印'),
        ('Copy', '复制'),
        ('CSV', 'CSV'),
        ('Excel', 'Excel'),
        ('PDF', 'PDF'),
        ('Column visibility', '列可见性'),
        ('State save:', '状态保存：'),
        ('Restore state', '恢复状态'),
        ('Search:', '搜索：'),
        ('Show _MENU_ entries', '显示 _MENU_ 条'),
        ('No entries found', '未找到条目'),
        ('Showing _START_ to _END_ of _TOTAL_ entries', '显示 _START_ 到 _END_ 条，共 _TOTAL_ 条'),
        ('Showing 0 to 0 of 0 entries', '显示 0 到 0 条，共 0 条'),
        ('(filtered from _MAX_ total entries)', '（从 _MAX_ 条记录中过滤）'),
        ('_MENU_ entries per page', '每页 _MENU_ 条'),
        ('Show _MENU_ entries', '显示 _MENU_ 条'),
        ('Nothing found', '未找到'),
        ('All', '全部'),
        ('First', '首页'),
        ('Previous', '上一页'),
        ('Next': '下一页'),
        ('Last': '末页'),
        (': Activate to sort column ascending', ': 点击升序排列'),
        (': Activate to sort column descending', ': 点击降序排列'),
        ('_INFO_', '_INFO_'),
        ('_START_', '_START_'),
        ('_END_', '_END_'),
        ('_TOTAL_', '_TOTAL_'),
        ('_PAGE_', '_PAGE_'),
        ('_PAGES_', '_PAGES_'),
        ('_MENU_', '_MENU_'),
    ]
    
    lines = []
    lines.append('-- 额外前端/数据库硬编码字符串翻译')
    lines.append('-- 不在 .po 文件中的常见 UI 词汇')
    lines.append('')
    
    for source, trans in extra_terms:
        s = source.replace("'", "\\'")
        t = trans.replace("'", "\\'")
        lines.append(
            f"INSERT INTO tabTranslation (name, language, source_text, translated_text) "
            f"VALUES (UUID(), 'zh', '{s}', '{t}') "
            f"ON DUPLICATE KEY UPDATE translated_text=VALUES(translated_text);"
        )
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    
    return len(extra_terms)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    files = [
        ('frappe_zh.po', 'frappe_zh_filled.po'),
        ('erpnext_zh.po', 'erpnext_zh_filled.po'),
    ]
    
    print('=' * 60)
    print('ERPNext 翻译填充工具 v2')
    print('=' * 60)
    
    all_stats = {}
    total_sql_count = 0
    
    for input_name, output_name in files:
        input_path = os.path.join(base_dir, input_name)
        output_path = os.path.join(base_dir, output_name)
        
        if not os.path.exists(input_path):
            print(f'\n[SKIP] {input_name}')
            continue
        
        print(f'\n[处理] {input_name}')
        stats = fill_po_file(input_path, output_path)
        all_stats[input_name] = stats
        
        print(f'  总条目: {stats["total"]}')
        print(f'  空翻译: {stats["empty"]}')
        print(f'  成功填充: {stats["filled"]}')
        print(f'  跳过: {stats["skipped"]}')
        print(f'  填充率: {stats["filled"]/max(stats["empty"],1)*100:.1f}%')
        
        sql_count = generate_sql_from_po(output_path)
        total_sql_count += sql_count
        print(f'  SQL: {sql_count} 条')
    
    # 生成额外翻译
    extra_sql_path = os.path.join(base_dir, 'extra_translations.sql')
    extra_count = generate_extra_translations_sql(extra_sql_path)
    total_sql_count += extra_count
    print(f'\n[额外] 前端硬编码字符串: {extra_count} 条')
    
    # 汇总
    print('\n' + '=' * 60)
    print('汇总')
    print('=' * 60)
    total_filled = sum(s['filled'] for s in all_stats.values())
    total_empty = sum(s['empty'] for s in all_stats.values())
    print(f'.po 填充: {total_filled} / {total_empty} ({total_filled/max(total_empty,1)*100:.1f}%)')
    print(f'SQL 总计: {total_sql_count} 条（含额外前端翻译）')
    print(f'\n输出文件:')
    for input_name, output_name in files:
        print(f'  {output_name}')
        print(f'  {output_name.replace(".po", "_filled.sql")}')
    print(f'  extra_translations.sql')


if __name__ == '__main__':
    main()
