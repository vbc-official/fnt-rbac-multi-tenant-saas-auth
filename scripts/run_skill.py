#!/usr/bin/env python3
"""Python runner and input validator for fnt-rbac-multi-tenant-saas-auth."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "423",
  "slug": "fnt-rbac-multi-tenant-saas-auth",
  "title": "Thiết kế phân quyền RBAC và cô lập dữ liệu Multi-Tenant cho phần mềm SaaS",
  "description": "Thiết kế kiến trúc xác thực, phân quyền theo vai trò (RBAC) và cô lập dữ liệu đa khách hàng (Multi-Tenant Isolation) cho phần mềm SaaS B2B, sử dụng PostgreSQL Row-Level Security (RLS) chống rò rỉ dữ liệu chéo (IDOR).",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Mô hình Multi-Tenancy",
      "detail": "Shared Database + Shared Schema có `tenant_id` (phổ biến cho SaaS) hoặc tách Schema/DB cho khách hàng Enterprise."
    },
    {
      "field": "Cây vai trò và quyền hạn (Permissions)",
      "detail": "Danh sách quyền chi tiết dạng `resource:action` (ví dụ `orders:read`, `orders:refund`, `reports:export`, `users:manage`)."
    },
    {
      "field": "Ngữ cảnh phiên làm việc (Session/JWT)",
      "detail": "Thông tin `user_id`, `tenant_id`, `role_ids` và danh sách `branch_ids` được phép truy cập."
    },
    {
      "field": "Yêu cầu chuyển đổi Tenant (Multi-Org)",
      "detail": "Hỗ trợ 1 người dùng thuộc nhiều công ty/cửa hàng và chuyển đổi workspace an toàn."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Thiết kế Schema User - Tenant - Role - Permission",
      "actions": [
        "Tách rõ `users` (tài khoản toàn cục) và `tenant_memberships` (liên kết user với tenant, lưu role và phạm vi chi nhánh). Một user có thể làm Giám đốc ở Tenant A nhưng chỉ là Kế toán ở Tenant B.",
        "Đảm bảo mọi bảng dữ liệu nghiệp vụ (orders, invoices, products, customers) đều có cột `tenant_id NOT NULL` và đặt composite index bắt đầu bằng `tenant_id`."
      ]
    },
    {
      "stepTitle": "Triển khai Row-Level Security (RLS) trên PostgreSQL",
      "actions": [
        "Bật `ALTER TABLE orders ENABLE ROW LEVEL SECURITY;` và tạo Policy: `CREATE POLICY tenant_isolation ON orders USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);`.",
        "Trong middleware kết nối DB của mỗi request, mở transaction hoặc set `SET LOCAL app.current_tenant_id = '...'` sau khi đã xác thực JWT."
      ]
    },
    {
      "stepTitle": "Xây dựng Middleware kiểm tra quyền RBAC (Deny-by-Default)",
      "actions": [
        "Áp dụng nguyên tắc mặc định từ chối (Deny-by-Default): mọi API route phải khai báo rõ quyền yêu cầu (ví dụ `@RequirePermission('invoices:create')`).",
        "Tuyệt đối không tin tưởng `tenant_id` gửi từ body/query của client; luôn lấy `tenant_id` từ JWT/Session đã ký ở server (hoặc đối chiếu user có membership hợp lệ với `X-Tenant-Id`)."
      ]
    },
    {
      "stepTitle": "Xử lý vô hiệu hóa quyền tức thì khi bị thu hồi",
      "actions": [
        "Khi admin đổi role hoặc khóa tài khoản nhân viên, tăng `auth_version` (hoặc xóa session/cache quyền trong Redis) để token cũ hết hiệu lực ngay lập tức.",
        "Ghi Audit Log cho mọi thao tác cấp quyền, thu hồi quyền hoặc chuyển đổi vai trò."
      ]
    },
    {
      "stepTitle": "Kiểm thử thâm nhập chéo Tenant (Cross-Tenant Isolation Test)",
      "actions": [
        "Viết bộ automated test tạo 2 tenant A và B, lấy token của User A cố tình gọi GET/PUT/DELETE vào `order_id` của Tenant B và xác nhận hệ thống trả 404/403.",
        "Kiểm tra cả các Background Job / Cron Job để đảm bảo khi xử lý hàng loạt không bị trộn dữ liệu giữa các tenant."
      ]
    }
  ],
  "rules": [
    "Mọi bảng dữ liệu nghiệp vụ bắt buộc có `tenant_id` và composite index `(tenant_id, id)` hoặc `(tenant_id, created_at)`.",
    "Tài khoản kết nối DB của ứng dụng KHÔNG được có quyền `SUPERUSER` hoặc `BYPASSRLS` (nếu có sẽ vô hiệu hóa hoàn toàn PostgreSQL RLS).",
    "Mọi endpoint phải trả 404 Not Found hoặc 403 Forbidden khi truy cập tài nguyên khác tenant, không được lộ thông tin bản ghi đó có tồn tại hay không."
  ],
  "pitfalls": [
    "Lấy `tenant_id` trực tiếp từ `req.body.tenantId` hoặc `req.query.tenantId` mà không kiểm tra người dùng có thuộc tenant đó không.",
    "Quên thêm `WHERE tenant_id = ?` ở một câu truy vấn báo cáo phức tạp hoặc câu lệnh xóa, gây rò rỉ dữ liệu khách hàng khác.",
    "Dùng tài khoản `postgres` superuser để chạy ứng dụng nên chính sách RLS bị bỏ qua hoàn toàn mà lập trình viên không hay biết."
  ],
  "checklist": [
    "Schema chuẩn Multi-Tenant (`tenants`, `users`, `tenant_memberships`, `roles`, `permissions`).",
    "Script bật PostgreSQL RLS và tài khoản DB `app_user` không có quyền `BYPASSRLS`.",
    "Middleware xác thực Tenant Context + kiểm tra quyền RBAC (`@RequirePermission`).",
    "Bộ test tự động chứng minh không thể truy cập dữ liệu chéo giữa Tenant A và Tenant B."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
