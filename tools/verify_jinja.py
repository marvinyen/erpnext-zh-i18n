def run():
    import frappe
    keys = [
        "Quick Help for Setting Permissions",
        "Meaning of Different Permission Types",
        "Permission Levels",
        "User Permissions",
        "Add a New Role",
        "Setup > User",
        "Allows the user to create new documents.",
        "Documents",
        "Archive",
        "Billing Contact",
    ]
    print("=== Jinja2 template translation verification ===")
    ok = 0
    fail = 0
    for s in keys:
        r = frappe._(s, "zh")
        if r != s and any('\u4e00' <= c <= '\u9fff' for c in r):
            ok += 1
            print(f"  OK: {s[:40]} -> {r[:40]}")
        else:
            fail += 1
            print(f"  FAIL: {s[:40]} -> {r[:40]}")
    print(f"\nResult: {ok} ok, {fail} failed")
