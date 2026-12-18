---
name: fnt-rbac-multi-tenant-saas-auth
description: >-
  Kích hoạt khi: Xây dựng phần mềm SaaS B2B (POS, CRM, Kế toán, HRM) phục vụ nhiều công ty/cửa hàng khác nhau trên cùng một hạ tầng CSDL dùng chung. Thiết kế kiến trúc xác thực, phân quyền theo vai trò (RBAC) và cô lập dữ liệu đa khách hàng (Multi-Tenant Isolation) cho phần mềm SaaS B2B, sử dụng PostgreSQL Row-Level Security (RLS) chống rò rỉ dữ liệu chéo (IDOR). Đầu ra: Schema chuẩn Multi-Tenant (`tenants`, `users`, `tenant_memberships`, `roles`, `permissions`).
---

# Thiết kế phân quyền RBAC và cô lập dữ liệu Multi-Tenant cho phần mềm SaaS

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-rbac-multi-tenant-saas-auth`

## 1. Khi nào kích hoạt
- Xây dựng phần mềm SaaS B2B (POS, CRM, Kế toán, HRM) phục vụ nhiều công ty/cửa hàng khác nhau trên cùng một hạ tầng CSDL dùng chung.
- Cần ngăn chặn triệt để lỗ hổng IDOR (Insecure Direct Object Reference) khiến công ty A nhìn thấy hoặc sửa được đơn hàng của công ty B.
- Cần hệ thống phân quyền linh hoạt theo vai trò (Chủ shop, Kế toán, Thu ngân, Nhân viên kho) và phạm vi chi nhánh.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Mô hình phân quyền RBAC (Role-Based Access Control - NIST RBAC) kết hợp kiểm soát phạm vi dữ liệu (Resource/Branch Scope).
- Cơ chế PostgreSQL Row-Level Security (RLS) ép buộc điều kiện `tenant_id = current_setting('app.current_tenant_id')::uuid` ngay tại tầng Database.
- Chuẩn bảo mật OWASP Top 10 (A01:2021 Broken Access Control) về phòng chống leo thang đặc quyền và truy cập chéo tenant.

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Mô hình Multi-Tenancy** | Shared Database + Shared Schema có `tenant_id` (phổ biến cho SaaS) hoặc tách Schema/DB cho khách hàng Enterprise. |
| **Cây vai trò và quyền hạn (Permissions)** | Danh sách quyền chi tiết dạng `resource:action` (ví dụ `orders:read`, `orders:refund`, `reports:export`, `users:manage`). |
| **Ngữ cảnh phiên làm việc (Session/JWT)** | Thông tin `user_id`, `tenant_id`, `role_ids` và danh sách `branch_ids` được phép truy cập. |
| **Yêu cầu chuyển đổi Tenant (Multi-Org)** | Hỗ trợ 1 người dùng thuộc nhiều công ty/cửa hàng và chuyển đổi workspace an toàn. |

## 4. Quy trình thực hiện từng bước
### Bước 1: Thiết kế Schema User - Tenant - Role - Permission
  - Tách rõ `users` (tài khoản toàn cục) và `tenant_memberships` (liên kết user với tenant, lưu role và phạm vi chi nhánh). Một user có thể làm Giám đốc ở Tenant A nhưng chỉ là Kế toán ở Tenant B.
  - Đảm bảo mọi bảng dữ liệu nghiệp vụ (orders, invoices, products, customers) đều có cột `tenant_id NOT NULL` và đặt composite index bắt đầu bằng `tenant_id`.

### Bước 2: Triển khai Row-Level Security (RLS) trên PostgreSQL
  - Bật `ALTER TABLE orders ENABLE ROW LEVEL SECURITY;` và tạo Policy: `CREATE POLICY tenant_isolation ON orders USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);`.
  - Trong middleware kết nối DB của mỗi request, mở transaction hoặc set `SET LOCAL app.current_tenant_id = '...'` sau khi đã xác thực JWT.

### Bước 3: Xây dựng Middleware kiểm tra quyền RBAC (Deny-by-Default)
  - Áp dụng nguyên tắc mặc định từ chối (Deny-by-Default): mọi API route phải khai báo rõ quyền yêu cầu (ví dụ `@RequirePermission('invoices:create')`).
  - Tuyệt đối không tin tưởng `tenant_id` gửi từ body/query của client; luôn lấy `tenant_id` từ JWT/Session đã ký ở server (hoặc đối chiếu user có membership hợp lệ với `X-Tenant-Id`).

### Bước 4: Xử lý vô hiệu hóa quyền tức thì khi bị thu hồi
  - Khi admin đổi role hoặc khóa tài khoản nhân viên, tăng `auth_version` (hoặc xóa session/cache quyền trong Redis) để token cũ hết hiệu lực ngay lập tức.
  - Ghi Audit Log cho mọi thao tác cấp quyền, thu hồi quyền hoặc chuyển đổi vai trò.

### Bước 5: Kiểm thử thâm nhập chéo Tenant (Cross-Tenant Isolation Test)
  - Viết bộ automated test tạo 2 tenant A và B, lấy token của User A cố tình gọi GET/PUT/DELETE vào `order_id` của Tenant B và xác nhận hệ thống trả 404/403.
  - Kiểm tra cả các Background Job / Cron Job để đảm bảo khi xử lý hàng loạt không bị trộn dữ liệu giữa các tenant.

## 5. Công thức & Quy tắc kiểm soát
- Mọi bảng dữ liệu nghiệp vụ bắt buộc có `tenant_id` và composite index `(tenant_id, id)` hoặc `(tenant_id, created_at)`.
- Tài khoản kết nối DB của ứng dụng KHÔNG được có quyền `SUPERUSER` hoặc `BYPASSRLS` (nếu có sẽ vô hiệu hóa hoàn toàn PostgreSQL RLS).
- Mọi endpoint phải trả 404 Not Found hoặc 403 Forbidden khi truy cập tài nguyên khác tenant, không được lộ thông tin bản ghi đó có tồn tại hay không.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Lấy `tenant_id` trực tiếp từ `req.body.tenantId` hoặc `req.query.tenantId` mà không kiểm tra người dùng có thuộc tenant đó không.
- [!] Quên thêm `WHERE tenant_id = ?` ở một câu truy vấn báo cáo phức tạp hoặc câu lệnh xóa, gây rò rỉ dữ liệu khách hàng khác.
- [!] Dùng tài khoản `postgres` superuser để chạy ứng dụng nên chính sách RLS bị bỏ qua hoàn toàn mà lập trình viên không hay biết.

### Checklist đầu ra bắt buộc
- [ ] Schema chuẩn Multi-Tenant (`tenants`, `users`, `tenant_memberships`, `roles`, `permissions`).
- [ ] Script bật PostgreSQL RLS và tài khoản DB `app_user` không có quyền `BYPASSRLS`.
- [ ] Middleware xác thực Tenant Context + kiểm tra quyền RBAC (`@RequirePermission`).
- [ ] Bộ test tự động chứng minh không thể truy cập dữ liệu chéo giữa Tenant A và Tenant B.
