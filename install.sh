#!/usr/bin/env bash
#
# ERPNext / Frappe 繁简中文翻译 一键汇入脚本
# 将本仓库 locale/ 下的 zh.po / zh_TW.po（含编译后的 .mo）复制到目标 bench
# 对应 app 的 locale 目录，编译 .mo 并重启，使中文界面立即生效。
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BENCH="${1:-${BENCH_PATH:-$HOME/frappe-bench}}"

echo "目标 bench: $BENCH"

if [ ! -d "$BENCH/apps/erpnext" ] || [ ! -d "$BENCH/apps/frappe" ]; then
  echo "错误：在 $BENCH 找不到 apps/erpnext 与 apps/frappe，请确认 bench 路径。" >&2
  echo "用法: ./install.sh /path/to/frappe-bench" >&2
  exit 1
fi

# 1. 复制 erpnext + frappe 的简/繁翻译（.po 源 + .mo 编译产物）
for app in erpnext frappe; do
  for lang in zh zh_TW; do
    dst_dir="$BENCH/apps/$app/$app/locale"
    mkdir -p "$dst_dir"
    cp "$SCRIPT_DIR/locale/$app/$lang.po" "$dst_dir/$lang.po"
    cp "$SCRIPT_DIR/locale/$app/$lang.mo" "$dst_dir/$lang.mo"
    echo "已复制 $app/$lang.{po,mo}"
  done
done

# 2. 编译 .mo（确保与当前 bench 版本兼容）
cd "$BENCH"
bench compile-po-to-mo erpnext
bench compile-po-to-mo frappe

# 3. 重启使翻译生效
bench restart

echo ""
echo "✅ 中文（简体 zh / 繁体 zh_TW）翻译已汇入并编译完成。"
echo "   在 用户设置 → 语言 中切换为 'Chinese (Simplified)' 或 'Chinese (Traditional)' 即可。"
