#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Crowdin 翻译上传脚本（多项目版，已验证可用方法）
==================================================================================
默认目标（两个都投）：
  1) ERPNext 专属项目  crowdin.com/project/erpnext-translations  (ID 251547)
  2) 官方 Frappe 生态项目 crowdin.com/project/frappe            (ID 639578)

本脚本采用「已验证可用」的上传方式：
  - 文件以**裸字节 body** POST 到 /storages（带 Crowdin-API-FileName 与 Content-Type 头），
    这是绕过环境与 Crowdin 多段上传限制后实测唯一可行的方式（返回 201 + storageId）。
  - 再以 json={"storageId":..., "fileId":...} POST 到 /projects/{pid}/translations/{lang}。

权限说明（重要）：
  - Crowdin 对 Gettext(.po) 翻译上传**强制要求 fileId**（源档数字 ID）。
  - 只有项目 **Manager** 才能 GET /projects/{pid}/files 取得 fileId；
    **Translator 角色该接口返回 403**，因此 Translator 无法通过 API 上传 .po 翻译。
  - 上传来源档(main.pot)同样需要 Manager 权限。
  => 故本脚本最适合「自建 Crowdin 项目（你是 Manager）」场景，与仓库 crowdin.yml 设计一致。
     若要贡献到 251547/639578 等他人项目且你只是 Translator，请改用 Crowdin Web UI 上传 .po。

用法：
  export CROWDIN_PAT=你的令牌
  export CROWDIN_PROJECT_IDS="251547,639578"   # 可选，默认即这两个
  python crowdin_upload_translations.py --check     # 校验 PAT + 列源档(需 Manager)
  python crowdin_upload_translations.py --upload    # 实际上传
"""

import os
import sys
import argparse
import requests

API_BASE = "https://api.crowdin.com/api/v2"

_PROJ_ENV = os.environ.get("CROWDIN_PROJECT_IDS", "251547,639578")
try:
    PROJECT_IDS = [int(x.strip()) for x in _PROJ_ENV.split(",") if x.strip()]
except ValueError:
    sys.exit("✗ CROWDIN_PROJECT_IDS 格式错误，应为逗号分隔数字，如 251547,639578")
if not PROJECT_IDS:
    sys.exit("✗ 未配置任何目标项目 ID")

PAT = os.environ.get("CROWDIN_PAT", "")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALE_DIR = os.path.join(REPO_ROOT, "locale")

# 本地 .po -> 官方 Crowdin 语言代码
LANG_MAP = {
    "zh": "zh-CN",       # 简体
    "zh_TW": "zh-TW",    # 繁体
}

# 应用 -> 本地 .po 文件
APP_FILES = {
    "erpnext": ["zh.po", "zh_TW.po"],
    "frappe": ["zh.po", "zh_TW.po"],
}


def auth_headers():
    if not PAT:
        sys.exit("✗ 未设置 CROWDIN_PAT 环境变量。请先 export CROWDIN_PAT=你的令牌")
    return {"Authorization": f"Bearer {PAT}"}


def validate_pat():
    r = requests.get(f"{API_BASE}/user", headers=auth_headers(), timeout=30)
    if r.status_code == 401:
        sys.exit("✗ 401 鉴权失败：PAT 无效或权限不足")
    r.raise_for_status()
    me = r.json()["data"]
    print(f"[OK] PAT 有效，账号：{me.get('username')} <{me.get('email')}>")
    return me


def api_get(path, params=None):
    r = requests.get(f"{API_BASE}{path}", headers=auth_headers(), params=params, timeout=30)
    if r.status_code == 401:
        sys.exit("✗ 401 鉴权失败：PAT 无效")
    r.raise_for_status()
    return r.json()


def storage_id(data: bytes, fname: str):
    """已验证可用：以裸字节 body 上传到 /storages，返回 storageId。"""
    h = auth_headers()
    h["Crowdin-API-FileName"] = fname
    h["Content-Type"] = "application/x-gettext"
    r = requests.post(f"{API_BASE}/storages", headers=h, data=data, timeout=120)
    if r.status_code == 403:
        sys.exit("✗ 403：该令牌无权访问 storage（需对项目有上传权限）")
    r.raise_for_status()
    return r.json()["data"]["id"]


def list_source_files(project_id):
    """仅 Manager 可调用；Translator 会抛 403。"""
    files = []
    offset = 0
    while True:
        data = api_get(f"/projects/{project_id}/files",
                       params={"limit": 500, "offset": offset})
        page = data.get("data", [])
        files.extend(page)
        if len(page) < 500:
            break
        offset += 500
    return files


def find_source(project_id, files, app):
    """返回 (fileId, baseName) 或 (None, None)。"""
    for f in files:
        d = f["data"]
        name = d["name"]
        ln = name.lower()
        if app.lower() in ln and (ln.endswith(".pot") or ln.endswith(".po")):
            if ln == f"{app.lower()}.pot":
                return d["id"], os.path.splitext(name)[0]
    for f in files:
        d = f["data"]
        name = d["name"]
        ln = name.lower()
        if app.lower() in ln and (ln.endswith(".pot") or ln.endswith(".po")):
            if ln == f"{app.lower()}.po":
                return d["id"], os.path.splitext(name)[0]
    for f in files:
        d = f["data"]
        name = d["name"]
        ln = name.lower()
        if app.lower() in ln and (ln.endswith(".pot") or ln.endswith(".po")):
            return d["id"], os.path.splitext(name)[0]
    return None, None


def do_check(project_id):
    print(f"\n========== 项目 {project_id} ==========")
    try:
        files = list_source_files(project_id)
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            print("✗ 403：当前令牌为 Translator 角色，无权列源档，无法通过 API 上传。")
            print("  请改用 Crowdin Web UI 上传 .po，或在自建项目(Manager)中运行本脚本。")
            return
        raise
    pots = [f["data"]["name"] for f in files
            if f["data"]["name"].endswith((".pot", ".po"))]
    print(f"[信息] 项目内来源档共 {len(pots)} 个：")
    for p in sorted(pots):
        print(f"    - {p}  (id={next(f['data']['id'] for f in files if f['data']['name']==p)})")
    print("[匹配] 本仓翻译将映射到的来源档：")
    for app in APP_FILES:
        fid, base = find_source(project_id, files, app)
        print(f"    {app:10s} -> {base + '.pot/.po' if base else '⚠ 未找到'} (fileId={fid})")


def do_upload(project_id):
    print(f"\n========== 上传到项目 {project_id} ==========")
    try:
        files = list_source_files(project_id)
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            print("✗ 403：Translator 无权列源档/取 fileId，无法 API 上传。")
            print("  贡献到他人项目请走 Crowdin Web UI；若要自动化请使用你是 Manager 的自建项目。")
            return 0, sum(len(v) for v in APP_FILES.values())
        raise
    total_ok = 0
    total_fail = 0
    for app, pos in APP_FILES.items():
        fid, base = find_source(project_id, files, app)
        if not base:
            print(f"  ⚠ {app}: 项目 {project_id} 未找到来源档，跳过")
            total_fail += len(pos)
            continue
        for po_name in pos:
            local_po = os.path.join(LOCALE_DIR, app, po_name)
            if not os.path.exists(local_po):
                print(f"  ⚠ 本地缺失 {local_po}，跳过")
                total_fail += 1
                continue
            lang = LANG_MAP.get(os.path.splitext(po_name)[0])
            if not lang:
                print(f"  ⚠ 无法映射语言 {po_name}，跳过")
                total_fail += 1
                continue
            data = open(local_po, "rb").read()
            try:
                sid = storage_id(data, f"{base}.po")
                r = requests.post(
                    f"{API_BASE}/projects/{project_id}/translations/{lang}",
                    headers=auth_headers(),
                    json={"storageId": sid, "fileId": fid},
                    timeout=120,
                )
                if r.status_code in (200, 201):
                    print(f"  ✓ {app}/{po_name} -> {lang} 上传成功")
                    total_ok += 1
                else:
                    print(f"  ✗ {app}/{po_name} -> {lang} 失败 HTTP {r.status_code}: {r.text[:200]}")
                    total_fail += 1
            except requests.HTTPError as e:
                print(f"  ✗ {app}/{po_name} -> {lang} 异常: {e}")
                total_fail += 1
    print(f"  [完成] 项目 {project_id}：成功 {total_ok} 个，失败 {total_fail} 个")
    return total_ok, total_fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="校验 PAT 并逐项目列来源档（需 Manager）")
    ap.add_argument("--upload", action="store_true", help="实际上传翻译（需 Manager）")
    args = ap.parse_args()
    if not (args.check or args.upload):
        ap.print_help()
        return
    validate_pat()
    if args.check:
        for pid in PROJECT_IDS:
            do_check(pid)
    if args.upload:
        g_ok = g_fail = 0
        for pid in PROJECT_IDS:
            ok, fail = do_upload(pid)
            g_ok += ok
            g_fail += fail
        print(f"\n[总计] 成功 {g_ok} 个，失败 {g_fail} 个")


if __name__ == "__main__":
    main()
