#!/bin/zsh
set -e

cd "$(dirname "$0")"

DEEPSEEK_KEY="$(security find-generic-password -a "$USER" -s "codex-deepseek-projects" -w 2>/dev/null || true)"
if [[ -z "$DEEPSEEK_KEY" ]]; then
  echo "没有在 Mac 钥匙串中找到 DeepSeek API Key。"
  echo "请先完成项目说明中的密钥配置。"
  read -k 1 "?按任意键退出…"
  exit 1
fi
export DEEPSEEK_API_KEY="$DEEPSEEK_KEY"
export DEEPSEEK_MODEL="${DEEPSEEK_MODEL:-deepseek-v4-flash}"
unset DEEPSEEK_KEY

echo "JDMatch Lite 正在启动，浏览器会自动打开。"
exec python3 run.py
