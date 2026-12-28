#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
用法: bash scripts/install.sh [--target-root DIR]

把 skill-forge 安装到 DSH 的用户技能目录。

选项:
  --target-root DIR   指定技能根目录（默认: DSH_SKILLS_DIR 或 ~/.dsh/skills）
  -h, --help          显示帮助

环境变量:
  DSH_SKILLS_DIR      技能根目录；--target-root 会覆盖它
  DSH_SKILL_BACKUPS_DIR  备份目录（默认: 技能根目录同级的 .skill-backups）

说明:
  - 目标位置为 <技能根目录>/skill-forge/。
  - 已有的 skill-forge 目录会先移动到带时间戳的备份目录。
  - 不会修改个人数据目录 ~/.dsh/skill-forge/。
EOF
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
TARGET_ROOT="${DSH_SKILLS_DIR:-$HOME/.dsh/skills}"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --target-root)
      if [ "$#" -lt 2 ]; then
        echo "错误: --target-root 需要一个目录参数" >&2
        exit 2
      fi
      TARGET_ROOT="$2"
      shift 2
      ;;
    --target-root=*)
      TARGET_ROOT="${1#*=}"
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

if [ -z "$TARGET_ROOT" ]; then
  echo "错误: 技能根目录不能为空" >&2
  exit 2
fi

for required in SKILL.md README.md LICENSE scripts/validate.sh scripts/validate_skill.py scripts/scaffold_skill.py templates/SKILL.md.tmpl; do
  if [ ! -f "$REPO_ROOT/$required" ]; then
    echo "错误: 仓库缺少 $required" >&2
    exit 1
  fi
done

bash "$REPO_ROOT/scripts/validate.sh" --root "$REPO_ROOT"

mkdir -p "$TARGET_ROOT"
TARGET_ROOT="$(cd -- "$TARGET_ROOT" && pwd)"
TARGET="$TARGET_ROOT/skill-forge"
BACKUP_ROOT="${DSH_SKILL_BACKUPS_DIR:-$(dirname -- "$TARGET_ROOT")/.skill-backups}"
STAGE="$(mktemp -d "$TARGET_ROOT/.skill-forge-stage.XXXXXX")"
trap 'rm -rf -- "$STAGE"' EXIT

mkdir -p "$STAGE/skill-forge"
for file in SKILL.md README.md LICENSE CHANGELOG.md; do
  if [ -f "$REPO_ROOT/$file" ]; then
    cp -- "$REPO_ROOT/$file" "$STAGE/skill-forge/$file"
  fi
done
for directory in scripts references templates cases assets docs; do
  if [ -d "$REPO_ROOT/$directory" ]; then
    cp -R -- "$REPO_ROOT/$directory" "$STAGE/skill-forge/$directory"
  fi
done

BACKUP=""
if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
  mkdir -p "$BACKUP_ROOT"
  BACKUP="$BACKUP_ROOT/skill-forge.backup.$(date +%Y%m%d-%H%M%S)"
  if [ -e "$BACKUP" ] || [ -L "$BACKUP" ]; then
    BACKUP="${BACKUP}-$$"
  fi
  mv -- "$TARGET" "$BACKUP"
  echo "已备份现有技能目录: $BACKUP"
fi

mv -- "$STAGE/skill-forge" "$TARGET"
trap - EXIT
rm -rf -- "$STAGE"

bash "$REPO_ROOT/scripts/validate.sh" --root "$TARGET"
echo "安装完成: $TARGET"
echo "在 DSH 中使用 /skill-forge 调用。个人数据目录 ~/.dsh/skill-forge/ 未被修改。"
