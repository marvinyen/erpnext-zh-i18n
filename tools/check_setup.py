def run():
    import frappe
    checks = {
        "Company": "SELECT count(*) FROM `tabCompany`",
        "Warehouse": "SELECT count(*) FROM `tabWarehouse`",
        "Item Group": "SELECT count(*) FROM `tabItem Group`",
        "Item": "SELECT count(*) FROM `tabItem`",
        "BOM": "SELECT count(*) FROM `tabBOM`",
        "Supplier": "SELECT count(*) FROM `tabSupplier`",
        "Customer": "SELECT count(*) FROM `tabCustomer`",
        "UOM": "SELECT count(*) FROM `tabUOM`",
        "Operation": "SELECT count(*) FROM `tabOperation`",
        "Workstation": "SELECT count(*) FROM `tabWorkstation`",
        "Purchase Order": "SELECT count(*) FROM `tabPurchase Order`",
        "Sales Order": "SELECT count(*) FROM `tabSales Order`",
        "Work Order": "SELECT count(*) FROM `tabWork Order`",
    }
    print("=== ERPNext 基础数据现状 ===")
    for name, sql in checks.items():
        try:
            cnt = frappe.db.sql(sql, as_dict=True)[0]["count(*)"]
            print(f"  {name:16s}: {cnt}")
        except Exception as e:
            print(f"  {name:16s}: ERROR {e}")

    # 公司名
    try:
        comp = frappe.get_all("Company", fields=["name", "abbr", "default_currency"])
        if comp:
            print(f"\n  公司: {comp[0]['name']} ({comp[0]['abbr']}) 货币={comp[0]['default_currency']}")
    except:
        pass
