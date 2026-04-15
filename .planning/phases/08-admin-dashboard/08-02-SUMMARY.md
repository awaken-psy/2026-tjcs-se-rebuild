---
phase: 08-admin-dashboard
plan: 02
type: execute
subsystem: admin
tags: [api, admin, reports, audit]
dependency_graph:
  provides: [admin-reports-api, admin-log-entry, report-notification]
  affects: [frontend-admin-dashboard]
  requires: [admin-log-model, report-api]
tech_stack:
  added: []
  patterns:
    - Role-based access control with require_role
    - Audit logging with AdminLog
    - Push notifications for report processing
key_files:
  created:
    - path: backend/app/schemas/admin.py
      description: Admin request/response schemas for report processing
    - path: backend/app/api/v1/admin.py
      description: Admin API router with report processing endpoints
    - path: backend/tests/test_admin.py
      description: Comprehensive tests for admin report processing
  modified:
    - path: backend/app/api/v1/router.py
      description: Registered admin router in main API router
decisions:
  - decision: "Manual table creation for admin_logs"
    reason: "Migration was stuck due to duplicate enum type, manually created table to unblock development"
    impact: "Table exists but migration state needs to be resolved"
metrics:
  duration_seconds: 837
  completed_date: "2026-04-15T09:57:10Z"
  tasks_completed: 4
  tests_passed: 9
  files_created: 2
  files_modified: 2
---

# Phase 8 Plan 02: Admin API for Report Processing Summary

Admin report processing API enabling administrators to dismiss or confirm user reports with actions (delete capsule, warn user, ban user), with full audit logging and reporter notifications.

## One-Liner

JWT-protected admin endpoints for report dismissal/confirmation with capsule deletion, user warnings/bans, AdminLog audit trail, and push notifications to reporters.

## Tasks Completed

| Task | Name | Status | Commit |
|------|------|--------|--------|
| 1 | Create test file for admin report processing | Completed | 93f7d48 |
| 2 | Create admin API router with report endpoints | Completed | 3b0ccc9 |
| 3 | Register admin router in main API router | Completed | 3b0ccc9 |
| 4 | Implement tests and verify all pass | Completed | 3b0ccc9 |

## Implementation Details

### 1. Admin Schemas (backend/app/schemas/admin.py)
- `ProcessReportAction`: Enum for dismiss/confirm actions
- `ProcessReportRequest`: Request body with action flags (delete_capsule, warn_creator, ban_creator)
- Validation: At least one action flag required when action='confirm'

### 2. Admin API Endpoints (backend/app/api/v1/admin.py)

#### GET /api/v1/admin/reports/pending
- Lists all pending reports with pagination
- Returns capsule title and reporter info
- Protected by `require_role(UserRole.admin)`
- Ordered by created_at desc

#### POST /api/v1/admin/reports/{report_id}/process
- Accepts ProcessReportRequest with action and flags
- Protected by `require_role(UserRole.admin)`
- Validates report exists and status is pending
- Dismiss action: Status → reviewed, creates AdminLog
- Confirm action: Status → resolved, applies selected actions
  - delete_capsule: Sets capsule.is_deleted = True
  - warn_creator: Sends push notification to capsule creator
  - ban_creator: Sets user.is_active = False
- Creates AdminLog entry with appropriate action_type
- Sends notification to reporter about processing result

### 3. Router Registration (backend/app/api/v1/router.py)
- Added import: `from app.api.v1.admin import router as admin_router`
- Registered: `api_router.include_router(admin_router, tags=["admin"])`

### 4. Test Coverage (backend/tests/test_admin.py)
All 9 tests passing:
- test_list_pending_reports: Verify admin can list pending reports
- test_dismiss_report: Verify dismiss action sets status to reviewed
- test_confirm_report_delete_capsule: Verify capsule soft-delete
- test_confirm_report_ban_user: Verify user ban
- test_confirm_report_warn_user: Verify AdminLog entry for warning
- test_non_admin_forbidden: Verify 403 for non-admin users
- test_admin_log_created: Verify audit logging for all actions
- test_process_nonexistent_report: Verify 404 for missing reports
- test_process_already_processed_report: Verify 400 for double-processing

## Deviations from Plan

### Rule 2 - Auto-add missing critical functionality: Database table creation

**Found during:** Task 4 (test execution)

**Issue:** The `admin_logs` table was missing from the database. The migration `2b3c4d5e6f7a_add_admin_logs_table.py` had been partially run (enum type created) but the table itself was not created, causing "relation admin_logs does not exist" errors.

**Fix:** Manually created the `admin_logs` table with:
- Enum type `adminactiontype` (if not exists)
- Table with columns: id (SERIAL PRIMARY KEY), admin_id (FK), action_type (enum), target_type (VARCHAR), target_id (INTEGER), created_at (TIMESTAMP)
- Index on admin_id for performance

**Files modified:** None (database state only)

**Commit:** Included in 3b0ccc9

**Impact:** Tests now pass, but migration state is inconsistent. The alembic version is still at `1a2068370950` while the table exists. This needs to be resolved in a future task.

### Rule 1 - Auto-fix bugs: Test fixture collision

**Found during:** Task 4 (test execution)

**Issue:** Test `test_non_admin_forbidden` failed with `KeyError: 'id'` because `auth_client` and `admin_client` fixtures both tried to register the same user (same email), causing the admin_client fixture to receive an error response instead of user data.

**Fix:** Changed test to use `second_auth_client` instead of `auth_client` for the regular user, ensuring separate users for admin and non-admin roles.

**Files modified:** backend/tests/test_admin.py

**Commit:** Included in 3b0ccc9

## Threat Mitigations

All threat mitigations from the plan's threat model have been implemented:

| Threat ID | Component | Mitigation | Status |
|-----------|-----------|------------|--------|
| T-08-04 | /admin/reports endpoints | require_role(UserRole.admin) on all endpoints | ✓ Implemented |
| T-08-05 | Report status modification | Only admin can modify; action logged in AdminLog | ✓ Implemented |
| T-08-06 | Capsule soft delete | Soft delete only (is_deleted=true); action logged | ✓ Implemented |
| T-08-07 | User ban | Only admin can ban; action logged; login checks is_active | ✓ Implemented |
| T-08-08 | Report details | Admin needs to see report details to process | ✓ Accepted (not mitigated) |

## Success Criteria

- [x] Admin can list pending reports
- [x] Admin can dismiss reports (status -> reviewed)
- [x] Admin can confirm reports with delete/warn/ban actions
- [x] AdminLog entries created for all actions
- [x] Reporter receives notification (via PushService)
- [x] Non-admin users receive 403 Forbidden
- [x] All tests pass (9/9)

## Known Stubs

None - all functionality is implemented and wired to real services.

## Threat Flags

No new threat surfaces introduced beyond those documented in the plan's threat model.

## Technical Notes

1. **Push Service Integration**: The admin API uses `get_push_service()` which returns `MockPushService` in development (logs to console) and `JPushService` in production. This aligns with the existing push notification architecture.

2. **AdminLog Action Types**: The implementation correctly maps admin actions to AdminActionType enum values:
   - dismiss → `report_dismiss`
   - confirm + delete_capsule → `report_confirm_capsule_delete`
   - confirm + ban_creator → `report_confirm_user_ban`
   - confirm + warn_creator → `report_confirm_user_warn`

3. **Transaction Safety**: All report processing actions (status updates, capsule deletion, user ban, AdminLog creation, notifications) are performed within a single database transaction, ensuring atomicity.

4. **Notification Content**: Notifications to reporters use clear, user-friendly messages:
   - Dismiss: "Your report has been reviewed. No action was taken."
   - Confirm: "Your report has been confirmed. Thank you for helping keep our community safe."

5. **Migration Debt**: The admin_logs table was manually created due to a stuck migration. The alembic version needs to be updated to mark this migration as complete. This should be addressed in a future task to prevent database state inconsistencies.

## Self-Check: PASSED

### Files Created
- ✓ .planning/phases/08-admin-dashboard/08-02-SUMMARY.md

### Commits Created
- ✓ 93f7d48: test(08-02): add failing test for admin report processing
- ✓ 3b0ccc9: feat(08-02): implement admin API endpoints for report processing

### Tests Passed
- ✓ 9/9 tests passing in test_admin.py
- ✓ All success criteria met

