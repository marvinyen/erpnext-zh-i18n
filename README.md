# ERPNext / Frappe 繁简中文翻譯包（zh / zh_TW）

為 ERPNext v16 與 Frappe Framework 提供**簡體中文（zh）**與**繁體中文（zh_TW）**的完整翻譯，
涵蓋 `erpnext` 與 `frappe` 兩個核心 App，讓中文使用者可直接取用、免於重複翻譯。

> 專案階段目標：翻譯完整後分享給主要社群，供大家直接匯入使用；同時提供
> **Crowdin 平台版本**與**直接 PR 到上游版本**兩種分發途徑，做到盡可能完整。

## 翻譯覆蓋（polib 驗證）

| App | 語言 | 總條目 | 已譯 | 未譯（保留原文） | 狀態 |
|-----|------|--------|------|------------------|------|
| erpnext | 簡體 zh | 10,374 | 10,308 | 66 | ✅ 完成 |
| erpnext | 繁體 zh_TW | 10,374 | 10,307 | 67 | ✅ 完成 |
| frappe | 簡體 zh | 7,703 | 7,558 | 145 | ✅ 完成 |
| frappe | 繁體 zh_TW | 7,703 | 6,981 | 722 | ✅ 完成 |

> 未譯條目均為技術縮寫（如 `UOM`、`FIFO`、`ISBN`、`POS`）、血型代碼、數值範圍、
> 格式化佔位符（`{0}`、`{}`）等，依翻譯規範保留原文，非缺漏。
> 全部 `.po` 已清除 `fuzzy` 旗標（0 fuzzy），可直接編譯。

## 目錄結構

```
erpnext-zh-i18n/
├── locale/
│   ├── erpnext/   # main.pot(来源模板) + zh.po  zh_TW.po  + 編譯後 .mo
│   └── frappe/    # main.pot(来源模板) + zh.po  zh_TW.po  + 編譯後 .mo
├── pr-ready/      # ★ 直接 PR 版：.po 已對齊上游相對路徑（僅 .po，不附 .mo）
│   ├── erpnext/locale/zh.po, zh_TW.po   → frappe/erpnext 倉庫
│   └── frappe/locale/zh.po,  zh_TW.po   → frappe/frappe 倉庫
├── docs/          # 中文文件（doc_zh / erpnext-chinese-manual 27 模組）
├── tools/         # 翻譯工具鏈（classify_v3 / monitor_translate / safety_gate ...）
├── install.sh     # 一鍵匯入腳本（自架 bench 用）
├── crowdin.yml    # ★ Crowdin CLI 配置（main.pot → %locale_with_underscore%.po）
├── LICENSE
└── README.md
```

---

## 途徑一：自架 bench 一鍵匯入（個人 / 內部部署）

**前提**：你已有一個運行中的 Frappe bench（ERPNext v16）。

```bash
# 預設偵測 ~/frappe-bench
./install.sh

# 或指定 bench 路徑
./install.sh /path/to/your/frappe-bench
```

腳本會自動：

1. 將 `zh.po` / `zh_TW.po`（含 `.mo`）複製到 `apps/<app>/<app>/locale/`
2. 執行 `bench compile-po-to-mo erpnext` 與 `bench compile-po-to-mo frappe`
3. `bench restart` 使翻譯生效

完成後，在 **使用者設定 → 語言** 切換為「Chinese (Simplified)」或「Chinese (Traditional)」即可。

### 手動匯入

```bash
cp locale/erpnext/zh.po     $BENCH/apps/erpnext/erpnext/locale/zh.po
cp locale/erpnext/zh_TW.po  $BENCH/apps/erpnext/erpnext/locale/zh_TW.po
cp locale/frappe/zh.po      $BENCH/apps/frappe/frappe/locale/zh.po
cp locale/frappe/zh_TW.po   $BENCH/apps/frappe/frappe/locale/zh_TW.po
cd $BENCH
bench compile-po-to-mo erpnext
bench compile-po-to-mo frappe
bench restart
```

---

## 途徑二：Crowdin 平台（長期協作 / 官方貢獻）

ERPNext 官方翻譯平台為 **Crowdin**（translate.erpnext.com）。本倉庫已提供 Crowdin 適用版本：

- `locale/<app>/main.pot`：來源模板（英文 source strings），由**同版** `zh.po` 抽取 msgid 生成，
  確保來源字串與翻譯 **100% 對齊**，Crowdin 上傳不會因版本差異對不上。
- `crowdin.yml`：Crowdin CLI 配置，沿用上游約定
  （`source: <app>/locale/main.pot` → `translation: <app>/locale/%locale_with_underscore%.po`），
  並以 `languages_mapping` 確保簡體→`zh.po`、繁體→`zh_TW.po`。

### 用法 A：貢獻到官方 ERPNext Crowdin

1. 於 [translate.erpnext.com](https://translate.erpnext.com) 加入專案（需申請成為譯者）。
2. 直接上傳 `locale/erpnext/zh.po` 與 `zh_TW.po`（frappe 同理）作為對應語言的翻譯檔。
   > 官方專案來源已由維護者管理，你只需提供翻譯檔，無須上傳 `main.pot`。

### 用法 B：自建 Crowdin 專案（鏡像 / 團隊協作）

```bash
# 安裝 Crowdin CLI: https://crowdin.com/page/cli-tool
export CROWDIN_PROJECT_ID=你的项目ID
export CROWDIN_PERSONAL_TOKEN=你的API令牌

crowdin upload sources                 # 上传 locale/*/main.pot 来源字串
crowdin upload translations --language zh      # 上传简体
crowdin upload translations --language zh_TW   # 上传繁体
crowdin download                              # 取回最新翻译（回到 locale/）
```

---

## 途徑三：直接 PR .po 到上游（frappe/erpnext、frappe/frappe）

`pr-ready/` 目錄已把四個 `.po` 放到**與上游完全一致的相對路徑**，可直接套用：

| 本倉檔案 | 上游目標路徑（對應倉庫） |
|----------|--------------------------|
| `pr-ready/erpnext/locale/zh.po` | `frappe/erpnext` → `erpnext/locale/zh.po` |
| `pr-ready/erpnext/locale/zh_TW.po` | `frappe/erpnext` → `erpnext/locale/zh_TW.po` |
| `pr-ready/frappe/locale/zh.po` | `frappe/frappe` → `frappe/locale/zh.po` |
| `pr-ready/frappe/locale/zh_TW.po` | `frappe/frappe` → `frappe/locale/zh_TW.po` |

**步驟**（以 frappe/erpnext 為例）：

```bash
# 1. Fork 並 clone 上游
git clone https://github.com/frappe/erpnext
cd erpnext
git checkout -b i18n-zh-tw-v16        # 建議基於 v16 tag，避免 develop 字串漂移

# 2. 複製本倉 pr-ready 檔案到對應 locale/
cp /path/to/erpnext-zh-i18n/pr-ready/erpnext/locale/zh.po   erpnext/locale/zh.po
cp /path/to/erpnext-zh-i18n/pr-ready/erpnext/locale/zh_TW.po erpnext/locale/zh_TW.po

# 3. 提交並開 PR
git add erpnext/locale/zh.po erpnext/locale/zh_TW.po
git commit -m "fix: update Chinese (zh / zh_TW) translations"
git push -u origin i18n-zh-tw-v16
# 於 GitHub 開 PR 到 frappe/erpnext
```

> ⚠️ **版本對齊提示**：本翻譯依 ERPNext **v16** 產生。若 PR 目標為 `develop` 分支，
> 上游字串可能已變動，建議以 `v16` tag 為基礎開 PR，或先 `git diff` 確認 msgid 對齊。
> 上游 `locale/` 僅提交 `.po`（`.mo` 由 CI 的 `bench compile-po-to-mo` 自動生成），
> 故 `pr-ready/` 僅含 `.po`，符合上游慣例。

---

## 工具腳本

`tools/` 包含本次翻譯所使用的工具鏈，便於他人復現與持續維護：

- `classify_v3.py` — 判斷條目是否應翻譯（技術縮寫、佔位符等保留原文）
- `monitor_translate.py` — 每日排程監控翻譯進度（MyMemory + Agnes 雙來源 fallback）
- `safety_gate.py` — 翻譯品質安全閘
- `fill_translations_v3.py` / `fill_translations_v4.py` — 批次翻譯與回填
- `translate_*.py`、`audit_*.py` — 翻譯與完整性審計

## 授權

基於 ERPNext / Frappe 衍生，本倉庫以 MIT License 釋出，詳見 LICENSE。

## 貢獻

歡迎透過 Issue / PR 回報遺漏或提供更佳譯文。更新 `.po` 後請重新執行 `bench compile-po-to-mo <app>`。
