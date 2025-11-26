#!/usr/bin/env bash
set -euo pipefail

# 定位到脚本所在目录，便于从任意位置调用
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 选择 Python 解释器，支持通过环境变量覆盖
PYTHON_BIN="${PYTHON:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  if command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
  else
    echo "Python 未找到，请安装 Python 或设置 PYTHON 环境变量." >&2
    exit 1
  fi
fi

if [ $# -lt 1 ]; then
  echo "用法: $0 <file.dbc> [-o 输出目录] [-f json text csv] [--indent 2] [-v]" >&2
  exit 1
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/dbc_decoder.py" "$@"
