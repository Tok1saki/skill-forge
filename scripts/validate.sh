#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
用法: bash scripts/validate.sh [--root DIR] [--standard-repo] [--explicit-only]

检查 skill 包或标准 skill 仓库的结构与关键规则。

选项:
  --root DIR          要校验的目录（默认: 本脚本所在仓库根目录）
  --standard-repo     同时要求 CHANGELOG、贡献指南、CI、安装与校验脚本
  --explicit-only     强制要求 disable-model-invocation: true
  -h, --help          显示帮助
EOF
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
ROOT="$REPO_ROOT"
EXTRA=()

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      if [ "$#" -lt 2 ]; then
        echo "错误: --root 需要一个目录参数" >&2
        exit 2
      fi
      ROOT="$2"
      shift 2
      ;;
    --root=*)
      ROOT="${1#*=}"
      shift
      ;;
    --standard-repo|--explicit-only)
      EXTRA+=("$1")
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "错误: 未知参数 '$1'" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [ ! -f "$SCRIPT_DIR/validate_skill.py" ]; then
  echo "错误: 缺少 $SCRIPT_DIR/validate_skill.py" >&2
  exit 1
fi

exec python3 "$SCRIPT_DIR/validate_skill.py" --root "$ROOT" "${EXTRA[@]}"
