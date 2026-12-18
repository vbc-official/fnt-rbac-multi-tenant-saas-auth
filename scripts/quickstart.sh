#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="423"
SKILL_SLUG="fnt-rbac-multi-tenant-saas-auth"
REPO_URL="https://github.com/vbc-official/fnt-rbac-multi-tenant-saas-auth.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Mô hình Multi-Tenancy" "Shared Database + Shared Schema có `tenant_id` (phổ biến cho SaaS) hoặc tách Schema/DB cho khách hàng Enterprise."
  printf '  - %s: %s\n' "Cây vai trò và quyền hạn (Permissions)" "Danh sách quyền chi tiết dạng `resource:action` (ví dụ `orders:read`, `orders:refund`, `reports:export`, `users:manage`)."
  printf '  - %s: %s\n' "Ngữ cảnh phiên làm việc (Session/JWT)" "Thông tin `user_id`, `tenant_id`, `role_ids` và danh sách `branch_ids` được phép truy cập."
  printf '  - %s: %s\n' "Yêu cầu chuyển đổi Tenant (Multi-Org)" "Hỗ trợ 1 người dùng thuộc nhiều công ty/cửa hàng và chuyển đổi workspace an toàn."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Schema chuẩn Multi-Tenant (`tenants`, `users`, `tenant_memberships`, `roles`, `permissions`)."
  printf '%s\n' "2. [ ] Script bật PostgreSQL RLS và tài khoản DB `app_user` không có quyền `BYPASSRLS`."
  printf '%s\n' "3. [ ] Middleware xác thực Tenant Context + kiểm tra quyền RBAC (`@RequirePermission`)."
  printf '%s\n' "4. [ ] Bộ test tự động chứng minh không thể truy cập dữ liệu chéo giữa Tenant A và Tenant B."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
