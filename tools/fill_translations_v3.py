#!/usr/bin/env python3
"""
ERPNext 翻译填充工具 v3 (精简版)
- 填充 .po 空翻译 + 额外前端字符串
- 输出: 合并后的 SQL 文件
"""
import polib
import os
import re
import json

TERM_MAP = {
    # === 最高频 UI ===
    'Notification': '通知', 'Notifications': '通知',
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
    'Tax': '税', 'Discount': '折扣', 'Settings': '设置', 'Setup': '设置',
    'Create': '新建', 'Save': '保存', 'Delete': '删除', 'Cancel': '取消',
    'Submit': '提交', 'Update': '更新', 'Edit': '编辑', 'View': '查看',
    'Search': '搜索', 'Print': '打印', 'Export': '导出', 'Import': '导入',
    'Home': '首页', 'Dashboard': '仪表板', 'Module': '模块', 'Menu': '菜单',

    # === 销售 ===
    'Selling Setup': '销售设置', 'Sales Order': '销售订单', 'Sales Orders': '销售订单',
    'Sales Invoice': '销售发票', 'Quotation': '报价单', 'Delivery Note': '送货单',
    'Customer Group': '客户组', 'Territory': '地区', 'Sales Person': '销售人员',
    'Campaign': '活动', 'Lead': '线索', 'Opportunity': '商机',
    'Create Customer': '新建客户', 'Create Sales Invoice': '新建销售发票',
    'Create Sales Order': '新建销售订单', 'View Sales Order Analysis': '查看销售订单分析',
    'Review Selling Settings': '检查销售设置', 'Selling': '销售', 'POS': 'POS',
    'Sales Order Trends': '销售订单趋势', 'Sales Invoice Trends': '销售发票趋势',
    'Quotation Trends': '报价单趋势',

    # === 采购 ===
    'Buying Setup': '采购设置', 'Purchase Order': '采购订单', 'Purchase Orders': '采购订单',
    'Purchase Invoice': '采购发票', 'Purchase Receipt': '采购入库',
    'Supplier Quotation': '供应商报价', 'Supplier Group': '供应商组',
    'Create supplier': '新建供应商', 'Create Purchase Invoice': '新建采购发票',
    'Create Purchase Order': '新建采购订单', 'View Purchase Order Analysis': '查看采购订单分析',
    'Review Buying Settings': '检查采购设置', 'Buying': '采购',
    'Request for Quotation': '询价单', 'Subcontracting': '委外',
    'Subcontract Order': '委外订单', 'Purchase Order Trends': '采购订单趋势',
    'Purchase Receipt Trends': '采购入库趋势', 'Purchase Invoice Trends': '采购发票趋势',

    # === 库存 ===
    'Stock Entry': '库存分录', 'Stock Balance': '库存余额', 'Stock Ledger': '库存明细账',
    'Material Request': '物料需求', 'Stock': '库存', 'Batch': '批次',
    'Serial No': '序列号', 'Bin': '库位', 'Item Group': '物料组',
    'Available Stock': '可用库存', 'Warehouse Type': '仓库类型',

    # === 制造 ===
    'Manufacturing Setup': '制造设置', 'Work Order': '工单', 'Work Orders': '工单',
    'Production Plan': '生产计划', 'BOM': '物料清单', 'Bill of Materials': '物料清单',
    'Operation': '工序', 'Workstation': '工作站', 'Job Card': '作业卡',
    'Quality Inspection': '质检', 'Raw Material': '原材料', 'Finished Good': '成品',
    'WIP Work Orders': '在制工单', 'Create Raw Material': '新建原材料',
    'Create Finished Good': '新建成品', 'Create Operation': '新建工序',
    'Create Bill of Materials': '新建物料清单', 'Create Work Order': '新建工单',
    'View Work Order Summary': '查看工单汇总', 'Review Manufacturing Settings': '检查制造设置',
    'Manufacturing': '制造', 'Timesheet': '工时表', 'Downtime Entry': '停机记录',
    'Quality Inspection Summary': '质检汇总', 'Work Instruction': '作业指示',

    # === 财务 ===
    'Trial Balance': '试算表', 'Balance Sheet': '资产负债表',
    'Profit and Loss': '损益表', 'Accounts Payable': '应付账款',
    'Accounts Receivable': '应收账款', 'Payment Entry': '付款分录',
    'Journal Entry': '日记账分录', 'Fiscal Year': '财年', 'Budget': '预算',
    'Expense Claim': '费用报销', 'Cost Center': '成本中心',
    'Accounts Payable Summary': '应付账款汇总',
    'Accounts Receivable Summary': '应收账款汇总',
    'Bank Clearance Summary': '银行清算汇总',

    # === 项目 ===
    'Project': '项目', 'Project Setup': '项目设置', 'Task': '任务',
    'Project Summary': '项目汇总', 'Review Project Settings': '检查项目设置',

    # === HR ===
    'Employee': '员工', 'Department': '部门', 'Designation': '职位',
    'Salary Slip': '工资单', 'Leave Application': '请假申请', 'Attendance': '考勤',
    'HR Settings': '人力资源设置',

    # === 状态值 ===
    'Draft': '草稿', 'Submitted': '已提交', 'Cancelled': '已取消',
    'Approved': '已批准', 'Rejected': '已拒绝', 'Closed': '已关闭',
    'Completed': '已完成', 'Pending': '待处理', 'Active': '有效',
    'Disabled': '已禁用', 'Loading...': '加载中...',
    'No data available': '暂无数据', 'No records found': '未找到记录',
    'Successfully': '成功', 'Error': '错误', 'Warning': '警告',

    # === 单位 ===
    'Nos': '个', 'Set': '套', 'Piece': '件', 'Litre': '升',
    'Kg': '千克', 'Ton': '吨', 'Meter': '米', 'Hour': '小时',
    'Day': '天', 'Week': '周', 'Month': '月', 'Year': '年',

    # === Getting Started 步骤 ===
    'Quality Setup': '质量设置', 'Asset Setup': '资产管理设置',
    'Stock Setup': '库存设置', 'Website Setup': '网站设置',
    'Integration Setup': '集成设置', 'Customization Setup': '自定义设置',
    'Create Item': '新建物料', 'Create Project': '新建项目', 'Create Task': '新建任务',
    'Create Employee': '新建员工', 'Create Department': '新建部门',
    'Create Holiday List': '新建假日列表', 'Create Leave Type': '新建请假类型',
    'Create Asset Category': '新建资产类别', 'Create Asset': '新建资产',
    'Create Quality Goal': '新建质量目标', 'Create Inspection': '新建检验',
    'Create Website Page': '新建网页', 'Create Blog Post': '新建博客文章',
    'Configure Email': '配置邮件', 'Configure Integration': '配置集成',
    'Customize Form': '自定义表单', 'Create Custom Field': '新建自定义字段',
    'Create Custom Role': '新建自定义角色', 'Create Print Format': '新建打印格式',

    # === Workspace 卡片标题 ===
    'Purchase Orders Count': '采购订单数量', 'Total Purchase Amount': '采购总金额',
    '打开工作订单': '打开工单', '生产的产品数量': '产品产量', '采购订单趋势': '采购订单趋势',
    'Items & Pricing': '物料与定价', '物料需求': '物料需求',
    '商品价格': '商品价格', '价格表': '价格表', '产品包': '产品包',
    '项目群组': '项目群组', '物料列表': '物料列表',
    '工作指示': '作业指示', '生产计划': '生产计划',
    '存货分录': '库存分录', 'Workstation Type': '工作站类型',
    'Workstation': '工作站', '生产': '生产', '采购': '采购',
    '报价': '报价', '销售': '销售',

    # === DataTable 前端 ===
    'Showing _START_ to _END_ of _TOTAL_ entries': '显示 _START_ 到 _END_ 条，共 _TOTAL_ 条',
    'Showing 0 to 0 of 0 entries': '显示 0 到 0 条，共 0 条',
    'No matching records found': '未找到匹配记录',
    'No data available in table': '表中暂无数据',
    'Copy': '复制', 'CSV': 'CSV', 'Excel': 'Excel', 'PDF': 'PDF',
    'Print': '打印', 'First': '首页', 'Previous': '上一页',
    'Next': '下一页', 'Last': '末页', 'All': '全部',
    'Activate to sort column ascending': '点击升序排列',
    'Activate to sort column descending': '点击降序排列',
    'entries': '条', 'of': '/', 'to': '至',
    'filtered from': '从...过滤', 'Show _MENU_ entries': '显示 _MENU_ 条',
    'Nothing found': '未找到', 'Processing...': '处理中...', 'Please wait...': '请稍候...',
    'Search:': '搜索：', 'Column visibility': '列可见性',
    'Copy to clipboard': '复制到剪贴板',
}

# 模式规则
PATTERNS = [
    (r'^Create (\w[\w\s]*?)$', lambda m: f'新建{_t(m.group(1))}'),
    (r'^View (\w[\w\s]*?)$', lambda m: f'查看{_t(m.group(1))}'),
    (r'^Review (\w[\w\s]*?)$', lambda m: f'检查{_t(m.group(1))}'),
    (r'^(\w[\w\s]*?) Setup$', lambda m: f'{_t(m.group(1).strip())}设置'),
    (r'^(\w[\w\s]*?) Summary$', lambda m: f'{_t(m.group(1).strip())}汇总'),
    (r'^(\w[\w\s]*?) Analysis$', lambda m: f'{_t(m.group(1).strip())}分析'),
    (r'^(\w[\w\s]*?) Trends$', lambda m: f'{_t(m.group(1).strip())}趋势'),
    (r'^(\w[\w\s]*?) Count$', lambda m: f'{_t(m.group(1).strip())}数量'),
    (r'^(\w[\w\s]*?) Amount$', lambda m: f'{_t(m.group(1).strip())}金额'),
    (r'^(\d+)/(\d+) steps completed$', lambda m: f'{m.group(1)}/{m.group(2)} 步骤已完成'),
    (r'^(\d+)% completed$', lambda m: f'{m.group(1)}% 完成'),
    (r"^You haven't created a (.+?)( yet)?$", lambda m: f'您尚未创建{_t(m.group(1))}'),
    (r'^Create your first (.+)$', lambda m: f'创建您的第一个{_t(m.group(1))}'),
]


def _t(text):
    """快捷翻译"""
    if not text:
        return ''
    ts = text.strip()
    if ts in TERM_MAP:
        return TERM_MAP[ts]
    tl = ts.lower()
    for k, v in TERM_MAP.items():
        if k.lower() == tl:
            return v
    return ts


def translate_term(text):
    if not text or not text.strip():
        return None
    ts = text.strip()
    if ts in TERM_MAP:
        return TERM_MAP[ts]
    tl = ts.lower()
    for k, v in TERM_MAP.items():
        if k.lower() == tl:
            return v
    for pat, fn in PATTERNS:
        m = re.match(pat, ts)
        if m:
            try:
                r = fn(m)
                if r and r != ts:
                    return r
            except Exception:
                pass
    return None


def _sql_row(source, translated):
    """生成一行安全 SQL：仅当 (language='zh', source_text) 不存在时才插入，避免重复。
    使用 SQL 标准双单引号转义 (''), 避免反斜杠导致 mariadb 客户端解析失败。"""
    s = source.replace("'", "''")
    t = translated.replace("'", "''")
    return (
        f"INSERT INTO tabTranslation (name, language, source_text, translated_text) "
        f"SELECT UUID(), 'zh', '{s}', '{t}' "
        f"FROM DUAL WHERE NOT EXISTS ("
        f"SELECT 1 FROM tabTranslation t WHERE t.language='zh' AND t.source_text='{s}');"
    )


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    total_sql = []
    pairs = []
    count = 0

    # 1. 从 .po 文件提取翻译
    for po_name in ['frappe_zh.po', 'erpnext_zh.po']:
        po_path = os.path.join(base, po_name)
        if not os.path.exists(po_path):
            print(f'跳过 (文件不存在): {po_path}')
            continue
        po = polib.pofile(po_path)
        filled = 0
        skipped = 0
        for entry in po:
            if entry.msgstr and entry.msgstr.strip():
                total_sql.append(_sql_row(entry.msgid, entry.msgstr))
                pairs.append((entry.msgid, entry.msgstr))
                count += 1
            elif not entry.msgid_plural:
                tr = translate_term(entry.msgid)
                if tr:
                    total_sql.append(_sql_row(entry.msgid, tr))
                    pairs.append((entry.msgid, tr))
                    count += 1
                    filled += 1
                else:
                    skipped += 1
        print(f'{po_name}: 已有+新增={count}, 本文件新填充={filled}, 空跳过={skipped}')

    # 2. 额外前端字符串 (列表: (原文, 译文))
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
        ('Friday', '星期五'), ('Last Quarter', '上季度'),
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
        ('Value of Scrapped Asset', '报废资产价值'),
        ('Peck (UK)', '英制配克'), ('Poundal', '磅达'),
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
    ]

    for s, t in extra:
        total_sql.append(_sql_row(s, t))
        pairs.append((s, t))
        count += 1

    # 输出 JSONL (用于参数化导入, 避免换行/引号转义问题)
    jsonl_path = os.path.join(base, 'translations_data.jsonl')
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for s, t in pairs:
            f.write(json.dumps([s, t], ensure_ascii=False) + '\n')
    print(f'JSONL: {len(pairs)} 对 -> {jsonl_path}')

    # 输出 SQL
    sql_path = os.path.join(base, 'all_translations_filled.sql')
    header = [
        '-- ERPNext 全量翻译 SQL (v3)',
        '-- 包含: .po 已有翻译 + .po 新填充翻译 + 额外前端字符串',
        f'-- 总计: {count} 条',
        '',
    ]
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(header) + '\n')
        f.write('\n'.join(total_sql) + '\n')

    print(f'\n总计 SQL: {count} 条 -> {sql_path}')


if __name__ == '__main__':
    main()
