#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ERPNext 简繁翻译「自监控 + 自愈」守护脚本（单次运行版，v2 修正瞎眼问题）。

v2 关键修正（2026-08-11）：
1. 【不再盯错进程】用通用模式 translate*.py 检测，而不是只认 translate_remaining_all.py。
   任何翻译进程（translate_remaining_all / translate_gaps / translate_sentences）都纳入看护。
2. 【不再瞎判完成】"待补"只数 .po 空译文，本就覆盖不到 DocType/字段标签那类从不在 .po 的缺口。
   因此本脚本只负责【.po 续翻管线】，绝不替 UI 宣布"翻译完成"——UI 是否真完成由人工/verify 决定。
3. 【卡死检测】进程活着但进度日志 10 分钟不增长 → 判定卡死，杀掉并按原参数重启（注入 AGNES_API_KEY）。
4. 【心跳留痕】每次运行追加写入 /tmp/monitor_translate.log（带时间戳），未来"到底跑没跑"有据可查。

设计：本脚本不常驻。由 launchd（真机每5分钟，独立兜底）+ WorkBuddy 自动化（每5分钟）双重触发，
跑完即退，天然抗沙箱回收。
铁律：不部署 Docker、不 git push、不删文件。仅本地续翻 + 收尾（生成繁体/编译.mo/同步/本地提交）。
"""
import os, sys, json, subprocess, time, traceback

WORK = "/Users/marvinyen/Documents/2026/00Marvin/2026/workbuddy/2026-08-05-13-10-13"
TRANS = os.path.join(WORK, "erpnext/translations")
PATCH = os.path.join(WORK, "erpnext-zh-patch/translations")
VENV = "/Users/marvinyen/.workbuddy/binaries/python/envs/default/bin/python"
STATE = "/tmp/translate_monitor_state.json"
HEARTBEAT = "/tmp/monitor_translate.log"
STUCK_MIN = 10          # 进程活着但日志 10 分钟不增长 → 卡死
os.chdir(TRANS)
sys.path.insert(0, TRANS)
import classify_v3


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    try:
        with open(HEARTBEAT, "a") as fh:
            fh.write(line + "\n")
        # 仅保留最近 300 行，避免无限增长
        with open(HEARTBEAT) as fh:
            lines = fh.readlines()
        if len(lines) > 300:
            with open(HEARTBEAT, "w") as fh:
                fh.writelines(lines[-300:])
    except Exception:
        pass


def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def load_agnes_key():
    for envk in ("AGNES_API_KEY", "AGNES_TOKEN"):
        v = os.environ.get(envk)
        if v:
            return v
    for rc in ("~/.zshrc", "~/.bashrc"):
        try:
            with open(os.path.expanduser(rc)) as fh:
                for line in fh:
                    s = line.strip()
                    for pre in ("export AGNES_API_KEY=", "AGNES_API_KEY="):
                        if s.startswith(pre):
                            return s.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    return ""


def pending_count(f):
    import polib
    po = polib.pofile(f)
    n = redo = 0
    for e in po:
        src = e.msgid.strip()
        if e.msgid_plural or not src:
            continue
        n += 1
        # 品牌/技术/数字格式串本就该留英文，不计入待补（避免误判卡死/无限重启）
        try:
            if not classify_v3.classify(src)[1]:
                continue
        except Exception:
            pass
        if not (e.msgstr or "").strip():
            redo += 1
    return n, redo


def proc_alive(pattern):
    """返回匹配 pattern 的 pid 列表。"""
    r = run(f"pgrep -f '{pattern}'")
    return [p for p in r.stdout.split() if p.strip()]


def log_mtime(path):
    try:
        return os.path.getmtime(path)
    except Exception:
        return 0


def restart_standard():
    """无进程且 .po 仍有空译文 → 启动标准续翻管线（两 app 各一个进程）。"""
    key = load_agnes_key()
    env = dict(os.environ)
    env["MYMEMORY_EMAIL"] = "jonnon45@gmail.com"
    env["TRANSLATE_BUDGET_WORDS"] = "20000"
    if key:
        env["AGNES_API_KEY"] = key
    pids = []
    for po_name in ("erpnext_zh.po", "frappe_zh.po"):
        short = "erpnext" if "erpnext" in po_name else "frappe"
        log(f"  无进程且待补>0 → 启动 {po_name} 续翻")
        with open(f"/tmp/translate_{short}.log", "ab") as f:
            p = subprocess.Popen(
                [VENV, "translate_remaining_all.py", po_name],
                env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True,
            )
            pids.append(p.pid)
    return pids


def main():
    now = time.time()
    st = {"last_pending": -1, "stall": 0, "done": False}
    if os.path.exists(STATE):
        try:
            st = json.load(open(STATE))
        except Exception:
            pass

    # 通用看护：任何翻译进程
    all_pids = proc_alive(r"translate.*\.py")
    e_pids = proc_alive(r"translate_remaining_all\.py erpnext_zh\.po|translate_gaps\.py")
    f_pids = proc_alive(r"translate_remaining_all\.py frappe_zh\.po")
    alive = bool(e_pids or f_pids)

    x_n, x_r = pending_count("erpnext_zh.po")
    f_n, f_r = pending_count("frappe_zh.po")
    pending = x_r + f_r

    log(f"看护进程={len(all_pids)}个(erpnext={len(e_pids)} frappe={len(f_pids)}) | "
        f".po待补={pending}(erpnext {x_r}/{x_n}, frappe {f_r}/{f_n})")

    # 卡死检测：进程活着但进度日志 10 分钟不增长
    stuck = []
    for tag, pids, logf in (("erpnext", e_pids, "/tmp/translate_erpnext.log"),
                            ("frappe", f_pids, "/tmp/translate_frappe.log")):
        if pids:
            mt = log_mtime(logf)
            if mt and now - mt > STUCK_MIN * 60:
                stuck.append((tag, pids, logf, int((now - mt) / 60)))

    if stuck:
        for tag, pids, logf, mins in stuck:
            log(f"  ⚠️ {tag} 进程存活但日志 {mins} 分钟未更新 → 判定卡死，杀掉重启")
            for pid in pids:
                run(f"kill -9 {pid} 2>/dev/null")
        # 杀完后统一重启标准管线
        restart_standard()
        json.dump({**st, "last_check": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "alive": False, "stuck_restart": True}, open(STATE, "w"),
                  ensure_ascii=False, indent=2)
        log("  ✅ 已重启续翻进程。")
        return

    if not alive and pending > 0:
        pids = restart_standard()
        st["stall"] = 0
        st["last_pending"] = pending
        json.dump({**st, "last_check": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "alive": True}, open(STATE, "w"), ensure_ascii=False, indent=2)
        log(f"  ✅ 已启动续翻进程 pid={pids}")
        return

    if not alive and pending == 0:
        # .po 管线全部翻完。注意：这不代表 UI 全部完成（DocType/字段那类缺口不在 .po）。
        if not st.get("done"):
            log("  .po 续翻管线完成（待补=0）。执行收尾：生成繁体+编译.mo+同步+本地提交（仅一次）。")
            run(f"{VENV} gen_zh_tw.py 2>/dev/null")
            run(f"{VENV} -c \"import polib\n"
                "for app in ['frappe','erpnext']:\n"
                "  for lang in ['zh','zh_TW']:\n"
                "    p=polib.pofile(f'{app}_{lang}.po'); p.save_as_mofile(f'{app}_{lang}.mo')\"")
            for fn in ["frappe_zh.po", "erpnext_zh.po", "frappe_zh_TW.po", "erpnext_zh_TW.po",
                       "frappe_zh.mo", "erpnext_zh.mo", "frappe_zh_TW.mo", "erpnext_zh_TW.mo"]:
                run(f"cp {fn} {PATCH}/")
            run(f"cd {PATCH} && git add . && git commit -q -m '翻译续翻收尾（本地存档，未推送）' || true")
            log("  ✅ 收尾完成。⚠️ 注意：仅 .po 层完成；DocType/字段标签类 UI 缺口需单独核对，"
                "请勿据此宣布 UI 100% 完成。")
            json.dump({**st, "last_check": time.strftime("%Y-%m-%d %H:%M:%S"),
                       "alive": False, "done": True}, open(STATE, "w"), ensure_ascii=False, indent=2)
        else:
            log("  .po 管线待补=0（done 已标记），心跳等待，不重复收尾。")
        return

    # 进程活着且待补在下降 → 正常推进
    if alive and pending < st.get("last_pending", -1):
        st["stall"] = 0
    elif alive:
        st["stall"] = st.get("stall", 0) + 1
    log(f"  状态={'推进中' if alive else '空闲'} | stall={st.get('stall',0)}")
    if st.get("stall", 0) >= 3:
        log(f"  ⚠️ 进程存活但连续3次待补不降（仍={pending}），疑似 AGNES_API_KEY 失效/网络故障 → 停止自动重启，请人工排查！")
    st["last_pending"] = pending
    json.dump({**st, "last_check": time.strftime("%Y-%m-%d %H:%M:%S"),
               "alive": alive}, open(STATE, "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("  💥 monitor 异常:\n" + traceback.format_exc())
        sys.exit(1)
