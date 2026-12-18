<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-rbac-multi-tenant-saas-auth.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-rbac-multi-tenant-saas-auth'
)

$ErrorActionPreference = 'Stop'
$SkillId = '423'
$SkillSlug = 'fnt-rbac-multi-tenant-saas-auth'
$RepoUrl = 'https://github.com/vbc-official/fnt-rbac-multi-tenant-saas-auth.git'

$RequiredInputs = @(
    @{ Field = 'Mô hình Multi-Tenancy'; Detail = 'Shared Database + Shared Schema có `tenant_id` (phổ biến cho SaaS) hoặc tách Schema/DB cho khách hàng Enterprise.' },
    @{ Field = 'Cây vai trò và quyền hạn (Permissions)'; Detail = 'Danh sách quyền chi tiết dạng `resource:action` (ví dụ `orders:read`, `orders:refund`, `reports:export`, `users:manage`).' },
    @{ Field = 'Ngữ cảnh phiên làm việc (Session/JWT)'; Detail = 'Thông tin `user_id`, `tenant_id`, `role_ids` và danh sách `branch_ids` được phép truy cập.' },
    @{ Field = 'Yêu cầu chuyển đổi Tenant (Multi-Org)'; Detail = 'Hỗ trợ 1 người dùng thuộc nhiều công ty/cửa hàng và chuyển đổi workspace an toàn.' }
)
$Checklist = @(
    'Schema chuẩn Multi-Tenant (`tenants`, `users`, `tenant_memberships`, `roles`, `permissions`).',
    'Script bật PostgreSQL RLS và tài khoản DB `app_user` không có quyền `BYPASSRLS`.',
    'Middleware xác thực Tenant Context + kiểm tra quyền RBAC (`@RequirePermission`).',
    'Bộ test tự động chứng minh không thể truy cập dữ liệu chéo giữa Tenant A và Tenant B.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Thiết kế phân quyền RBAC và cô lập dữ liệu Multi-Tenant cho phần mềm SaaS'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
