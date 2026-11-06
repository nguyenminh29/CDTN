# Schema vật lý P4 trên MySQL 8.4.13

Đối chiếu trực tiếp `helpdesk_dev`, migration `p4_002`, 06/11/2026. Bảng Alembic không nằm trong ERD nghiệp vụ. FK dùng RESTRICT; schema/model không drift theo MySQL integration test. [DDL đầy đủ](../../evidence/2026-11-06/P4-01-05/schema-current.json).

```mermaid
erDiagram
    assignment_runs {
        VARCHAR id PK
        VARCHAR snapshot_id
        INTEGER dispatch_version
        VARCHAR input_hash
        JSON input_json
        VARCHAR solver_status
        VARCHAR run_status
        BIGINT policy_version_id FK
        JSON metadata_json
        DATETIME created_at
    }
    categories {
        BIGINT id PK
        VARCHAR code
        VARCHAR name
        TINYINT is_active
    }
    dispatch_state {
        INTEGER id PK
        INTEGER version
        DATETIME updated_at
    }
    idempotency_records {
        BIGINT id PK
        BIGINT user_id FK
        VARCHAR operation
        VARCHAR key
        VARCHAR payload_hash
        VARCHAR state
        INTEGER response_code
        JSON response_json
        DATETIME created_at
        DATETIME expires_at
    }
    nlp_analyses {
        BIGINT id PK
        BIGINT ticket_id FK
        INTEGER input_revision
        VARCHAR config_hash
        JSON versions_json
        JSON raw_result_json
        DATETIME analyzed_at
    }
    notifications {
        BIGINT id PK
        BIGINT user_id FK
        BIGINT ticket_id FK
        BIGINT event_id FK
        VARCHAR kind
        VARCHAR message
        VARCHAR dedupe_key
        DATETIME read_at
        DATETIME created_at
    }
    policy_versions {
        BIGINT id PK
        VARCHAR version
        JSON config_json
        VARCHAR config_hash
        VARCHAR status
        BIGINT activated_by FK
        DATETIME activated_at
        DATETIME created_at
        INTEGER row_version
    }
    review_cases {
        BIGINT id PK
        BIGINT ticket_id FK
        INTEGER input_revision
        VARCHAR reason_code
        TINYINT blocker
        VARCHAR status
        VARCHAR dedupe_key
        BIGINT owner_supervisor_id FK
        JSON resolution_json
        DATETIME created_at
        DATETIME requested_at
        DATETIME resolved_at
    }
    roles {
        VARCHAR code PK
    }
    skills {
        BIGINT id PK
        VARCHAR code
        VARCHAR name
        TINYINT is_active
    }
    technician_skills {
        BIGINT technician_id FK
        BIGINT skill_id FK
        INTEGER level
        BIGINT verified_by FK
        DATETIME verified_at
    }
    technicians {
        BIGINT id PK
        BIGINT user_id FK
        BIGINT department_id
        TINYINT available
        INTEGER max_active
        INTEGER capacity_minutes
        INTEGER resource_version
        JSON availability_json
    }
    ticket_assignments {
        BIGINT id PK
        BIGINT ticket_id FK
        BIGINT technician_id FK
        VARCHAR source
        BIGINT assigned_by FK
        TEXT reason
        VARCHAR run_id FK
        BIGINT policy_version_id FK
        INTEGER input_revision
        INTEGER resource_version
        DATETIME assigned_at
        DATETIME accepted_at
        DATETIME ended_at
        VARCHAR end_reason
        BIGINT active_ticket_id
    }
    ticket_comments {
        BIGINT id PK
        BIGINT ticket_id FK
        BIGINT author_id FK
        TEXT body
        VARCHAR visibility
        DATETIME created_at
    }
    ticket_events {
        BIGINT id PK
        BIGINT ticket_id FK
        BIGINT actor_id FK
        VARCHAR type
        VARCHAR source
        JSON before_after_json
        TEXT reason
        VARCHAR correlation_id
        DATETIME created_at
    }
    ticket_required_skills {
        BIGINT ticket_id FK
        INTEGER input_revision
        BIGINT skill_id FK
        INTEGER min_level
        TINYINT mandatory
        FLOAT importance
        VARCHAR source
        TEXT evidence
    }
    tickets {
        BIGINT id PK
        VARCHAR code
        BIGINT requester_id FK
        VARCHAR title
        TEXT description
        VARCHAR impact
        VARCHAR urgency
        INTEGER input_revision
        INTEGER row_version
        VARCHAR ticket_status
        VARCHAR dispatch_status
        BIGINT category_id FK
        VARCHAR priority
        INTEGER priority_rank
        VARCHAR information_source
        BIGINT policy_version_id FK
        VARCHAR effective_data_hash
        INTEGER validated_revision
        BIGINT validated_by FK
        DATETIME validated_at
        INTEGER estimated_minutes
        INTEGER remaining_minutes
        DATETIME due_at
        TEXT solution
        INTEGER attempt_no
        DATETIME created_at
        DATETIME updated_at
        DATETIME resolved_at
        DATETIME closed_at
        BIGINT current_analysis_id FK
    }
    user_roles {
        BIGINT user_id FK
        VARCHAR role_code FK
    }
    users {
        BIGINT id PK
        VARCHAR email
        VARCHAR display_name
        VARCHAR password_hash
        TINYINT is_active
        DATETIME created_at
    }
    worker_jobs {
        BIGINT id PK
        VARCHAR type
        BIGINT entity_id FK
        INTEGER input_revision
        VARCHAR dedupe_key
        VARCHAR status
        DATETIME available_at
        INTEGER attempt_count
        VARCHAR lease_owner
        DATETIME lease_until
        TEXT last_error
        DATETIME created_at
        DATETIME finished_at
    }
    policy_versions ||--o{ assignment_runs : "policy_version_id"
    users ||--o{ idempotency_records : "user_id"
    tickets ||--o{ nlp_analyses : "ticket_id"
    ticket_events ||--o{ notifications : "event_id"
    tickets o|--o{ notifications : "ticket_id"
    users ||--o{ notifications : "user_id"
    users o|--o{ policy_versions : "activated_by"
    users o|--o{ review_cases : "owner_supervisor_id"
    tickets ||--o{ review_cases : "ticket_id"
    skills ||--o{ technician_skills : "skill_id"
    technicians ||--o{ technician_skills : "technician_id"
    users ||--o{ technician_skills : "verified_by"
    users ||--o{ technicians : "user_id"
    users o|--o{ ticket_assignments : "assigned_by"
    policy_versions ||--o{ ticket_assignments : "policy_version_id"
    assignment_runs o|--o{ ticket_assignments : "run_id"
    technicians ||--o{ ticket_assignments : "technician_id"
    tickets ||--o{ ticket_assignments : "ticket_id"
    users ||--o{ ticket_comments : "author_id"
    tickets ||--o{ ticket_comments : "ticket_id"
    users o|--o{ ticket_events : "actor_id"
    tickets o|--o{ ticket_events : "ticket_id"
    skills ||--o{ ticket_required_skills : "skill_id"
    tickets ||--o{ ticket_required_skills : "ticket_id"
    categories o|--o{ tickets : "category_id"
    nlp_analyses o|--o{ tickets : "current_analysis_id"
    policy_versions o|--o{ tickets : "policy_version_id"
    users ||--o{ tickets : "requester_id"
    users o|--o{ tickets : "validated_by"
    roles ||--o{ user_roles : "role_code"
    users ||--o{ user_roles : "user_id"
    tickets o|--o{ worker_jobs : "entity_id"
```

Guard ownership: `ticket_assignments.active_ticket_id` được sinh khi ended_at NULL, UNIQUE. Không có cột current_technician_id làm nguồn owner thứ hai. Các unique khác: email, role pair, technician user, skill pair, policy version, ticket code, analysis ticket/revision/config, job/review/notification dedupe, idempotency user/operation/key.

Index queue ưu tiên trạng thái/priority_rank/deadline; job status/available_at/id; assignment technician/ended_at; events ticket/created_at/id. Required skills là snapshot hiện hành, trước khi bỏ được lưu trong event/analysis. Các tính tổng workload được tính từ nguồn chuẩn, không lưu counter độc lập.
