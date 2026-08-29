def run():
    import frappe

    # 查 Role Permissions Manager 页面的描述/帮助文本来源
    targets = ["Role Permission Manager", "Role Permissions Manager",
               "Role Permissions", "Role Permission"]
    for dt in targets:
        try:
            d = frappe.get_doc("DocType", dt)
            if d:
                desc = d.description or ""
                help_txt = getattr(d, "help", "") or ""
                print(f"=== {dt} (name={d.name}) ===")
                if desc:
                    print(f"DESC: {repr(desc[:500])}")
                if help_txt:
                    print(f"HELP: {repr(help_txt[:500])}")
                # 也检查字段级别的 description
                for f in (d.fields or []):
                    fd = f.get("description","") or ""
                    if fd and len(fd) > 20:
                        print(f"  FIELD {f.get('label','?')} desc: {repr(fd[:200])}")
        except Exception as e:
            pass

    # 也查 Page
    for p in frappe.get_all("Page", fields=["name", "title"]):
        if "permission" in (p.title or "").lower() or "role" in (p.name or "").lower():
            try:
                doc = frappe.get_doc("Page", p.name)
                print(f"=== PAGE {p.name} ({p.title}) ===")
                print(f" content: {repr((doc.content or '')[:300])}")
            except:
                pass
