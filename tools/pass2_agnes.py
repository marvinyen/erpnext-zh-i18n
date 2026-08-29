"""第二遍：对 Agnes 第一遍漏译的用户可见串(42条中的应译部分)用更强 ERP 提示重译。
只翻：按钮/菜单/下拉项/打印格式名/颜色名。保留：品牌/技术/日期格式。
"""
import csv, re, json, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from translate_sentences import _agnes_once, AGNES_KEY
from retranslate_agnes import refined, sources as all_sources  # 复用精炼清单

# 已译的 161
with open('/tmp/gap_translations_agnes.json', encoding='utf-8') as f:
    done = json.load(f)

remaining = [s for s in all_sources if s not in done]
print('待补:', len(remaining))

STRONG_PROMPT = (
    "你是 ERPNext（开源 ERP 系统）界面本地化专家，把用户界面英文字符串翻译成简体中文。"
    "必须翻译每一条：包括按钮标签、菜单项、下拉选项、打印格式名称（如 'Sales Invoice Standard' → '销售发票标准'）、"
    "颜色名（如 'cyan' → '青色'）、状态词。\n"
    "仅当原文是著名品牌/软件名时才保留英文：Google, YouTube, Sendgrid, vim, vscode, wkhtmltopdf, "
    "Javascript, XLSX, Websocket, Nomatim, Frappe Mail, Office 365, Keycloak, Geoapify, OpenLDAP, SparkPost。\n"
    "日期格式串（如 mm/dd/yyyy, dd-mm-yyyy）必须原样保留不要翻译。\n"
    "只输出译文，不要引号，不要任何解释。"
)

def agnes_strong(text, retries=2):
    payload = json.dumps({
        "model": "agnes-2.0-flash",
        "messages": [
            {"role": "system", "content": STRONG_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": 0.3,
        "max_tokens": 2048,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://apihub.agnes-ai.com/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {AGNES_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    for _ in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = json.load(r)
            c = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            c = c.strip().strip('"').strip("'").strip()
            if c and re.search(r'[一-鿿]', c):
                return c
        except Exception:
            time.sleep(1.5)
    return None

new = {}
for i, s in enumerate(remaining):
    tr = agnes_strong(s)
    if tr:
        new[s] = tr
        print(f'  + {s!r} -> {tr!r}')
    if (i + 1) % 20 == 0:
        sys.stdout.flush()

done.update(new)
with open('/tmp/gap_translations_agnes.json', 'w', encoding='utf-8') as f:
    json.dump(done, f, ensure_ascii=False, indent=2)

still = [s for s in all_sources if s not in done]
print('最终已译:', len(done), '| 仍留英文:', len(still))
print('仍留英文(应均为品牌/技术/日期):', still)
print('DONE')
