import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
