# ERPNext / Frappe 繁简中文翻譯包（zh / zh_TW）

為 ERPNext v16 與 Frappe Framework 提供**簡體中文（zh）**與**繁體中文（zh_TW）**的完整翻譯，
涵蓋 `erpnext` 與 `frappe` 兩個核心 App，讓中文使用者可直接取用、免於重複翻譯。

> 專案階段目標：翻譯完整後分享給主要社群，供大家直接匯入使用。

## 翻譯覆蓋

| App | 語言 | 條目數 | 狀態 |
|-----|------|--------|------|
| erpnext | 簡體 zh | 10,308 | ✅ 完成 |
| erpnext | 繁體 zh_TW | 10,307 | ✅ 完成 |
| frappe | 簡體 zh | 7,538 | ✅ 完成 |
| frappe | 繁體 zh_TW | 6,961 | ✅ 完成 |

> 剩餘未翻譯條目均為技術縮寫（如 `UOM`、`FIFO`、`ISBN`）、血型代碼、數值範圍、格式化佔位符（`{0}`）等，
> 依翻譯規範保留原文，非缺漏。

## 目錄結構

```
erpnext-zh-i18n/
├── locale/
│   ├── erpnext/   # zh.po  zh_TW.po  + 編譯後 .mo
│   └── frappe/    # zh.po  zh_TW.po  + 編譯後 .mo
├── docs/          # 中文文件（doc_zh / erpnext-chinese-manual 27 模組）
├── tools/         # 翻譯工具腳本（classify_v3.py / monitor_translate.py / safety_gate.py ...）
├── install.sh     # 一鍵匯入腳本
├── LICENSE
└── README.md
```

## 一鍵匯入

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

## 手動匯入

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
