# Smart Incremental Backup & Restore System for Linux
## API Contract — Version 1.0 (Proposed)

**Purpose:** Common integration specification for the frontend, Flask backend and Linux backup engine.

**Team**
- Krish — Linux Shell Programming and Backup Engine
- Garima — Python Flask Backend
- Ishu — Frontend Development

**Project architecture**

Frontend (HTML, CSS, JavaScript)
→ Flask REST API
→ Bash Backup Scripts
→ Local / Remote Backup Storage

The frontend communicates only with Flask APIs. Flask communicates with the Bash scripts.

---

## 1. Common API conventions

- Base URL: `/api`
- Data format: JSON
- HTTP methods: GET, POST
- Character encoding: UTF-8
- All timestamps should use ISO 8601 format with timezone information.
- Backup IDs must uniquely identify individual backup versions.
- All API responses must contain a `status` field.
- Do not return success when an operation has failed.

### Standard success response

```json
{
  "status": "success",
  "message": "Operation completed successfully"
}
```

### Standard error response

```json
{
  "status": "error",
  "message": "Description of the error",
  "error_code": "VALIDATION_ERROR"
}
```

---

## 2. API endpoints

### A. Backend health

GET `/api/health`

Purpose: Verify that Flask is running.

Example response:

```json
{
  "status": "success",
  "message": "Backend is connected successfully"
}
```

### B. Dashboard statistics

GET `/api/stats`

Purpose: Retrieve actual dashboard statistics.

Example response:

```json
{
  "status": "success",
  "total_backups": 10,
  "successful_backups": 8,
  "failed_backups": 2,
  "storage_used_bytes": 1610612736
}
```

Statistics must come from actual backup metadata.

### C. Create backup

POST `/api/backups`

Purpose: Request a full or incremental backup.

Example request:

```json
{
  "source_paths": [
    "/home/ishu/Documents",
    "/home/ishu/Pictures",
    "/home/ishu/Projects"
  ],
  "backup_type": "incremental",
  "destination_type": "local",
  "destination_path": "/home/ishu/backups",
  "remote_host": null,
  "remote_username": null
}
```

For remote backups:

```json
{
  "source_paths": [
    "/home/ishu/Documents"
  ],
  "backup_type": "full",
  "destination_type": "remote",
  "destination_path": "/home/backupuser/backups",
  "remote_host": "192.168.1.100",
  "remote_username": "backupuser"
}
```

Allowed values:

- `backup_type`: `full`, `incremental`
- `destination_type`: `local`, `remote`

Example response:

```json
{
  "status": "success",
  "message": "Backup completed successfully",
  "backup_ids": [
    "backup_20261126_173000"
  ]
}
```

The backend must invoke Krish's actual backup script. It must not simulate a successful backup.

### D. Backup history

GET `/api/backups`

Purpose: Retrieve previous timestamped backup versions.

Example response:

```json
{
  "status": "success",
  "backups": [
    {
      "backup_id": "backup_20261126_173000",
      "source_path": "/home/ishu/Documents",
      "backup_type": "full",
      "timestamp": "2026-11-26T17:30:00+05:30",
      "backup_size_bytes": 262144000,
      "changed_file_count": 12,
      "status": "success"
    }
  ]
}
```

The API should eventually support filtering by backup type, status and date.

### E. Specific backup information

GET `/api/backups/<backup_id>`

Purpose: Retrieve metadata for one particular backup version.

### F. File changes

GET `/api/backups/<backup_id>/changes`

Purpose: Retrieve the file changes recorded for a specific backup.

Example response:

```json
{
  "status": "success",
  "added": [],
  "modified": [],
  "deleted": [],
  "unchanged": []
}
```

Each file entry should contain relevant information such as:

- File name
- Relative file path
- Change type
- Last modified timestamp, when available

### G. File preview

GET `/api/backups/<backup_id>/files`

Purpose: List files available in a selected backup version.

The API should return safe relative paths and suitable file metadata. It must not expose arbitrary server filesystem paths or allow path traversal.

### H. Restore backup

POST `/api/restore`

Purpose: Restore the exact backup version selected by the user.

Example request:

```json
{
  "backup_id": "backup_20261126_173000",
  "restore_destination": "/home/ishu/restored-files"
}
```

The backend must verify the selected backup exists and invoke the corresponding restore script.

It must never silently restore the latest version instead.

### I. Create backup schedule

POST `/api/schedules`

Example request:

```json
{
  "source_paths": [
    "/home/ishu/Documents"
  ],
  "destination_type": "local",
  "destination_path": "/home/ishu/backups",
  "remote_host": null,
  "remote_username": null,
  "frequency": "daily",
  "start_date": "2026-11-27",
  "time": "18:00"
}
```

Allowed frequencies:

- `daily`
- `weekly`
- `monthly`

The backend must connect this request to an actual scheduling mechanism. Saving the configuration alone does not satisfy the scheduling requirement.

### J. List backup schedules

GET `/api/schedules`

Purpose: Retrieve configured schedules and their current status.

### K. Cancel or delete a schedule

DELETE `/api/schedules/<schedule_id>`

Purpose: Remove a schedule and its corresponding system scheduling entry.

---

## 3. Backup metadata structure

Proposed metadata for each backup version:

```json
{
  "backup_id": "backup_20261126_173000",
  "source_paths": [
    "/home/ishu/Documents"
  ],
  "backup_type": "incremental",
  "destination_type": "local",
  "destination_path": "/home/ishu/backups",
  "timestamp": "2026-11-26T17:30:00+05:30",
  "backup_size_bytes": 262144000,
  "changed_file_count": 12,
  "status": "success",
  "changes": {
    "added": [],
    "modified": [],
    "deleted": [],
    "unchanged": []
  }
}
```

Metadata requirements:

1. Retain at least five timestamped backup versions.
2. Never overwrite previous backup versions.
3. Store backup timestamps.
4. Store backup sizes.
5. Store changed-file counts.
6. Record new, modified, deleted and unchanged files.
7. Allow restoration of any selected version.
8. Preserve metadata after application restart.

The exact storage format and backup directory structure must be coordinated with Krish.

---

## 4. Script-to-backend communication

Krish must provide the following information before final script integration:

- Exact Bash script filenames.
- Expected command-line arguments.
- Required environment variables, if any.
- Expected output format.
- Exit codes for success and failure.
- How backup IDs are generated.
- How backup versions are stored.
- How deleted files are represented.
- How restore selects a particular timestamp.
- How scheduling is created and removed.

Garima must use Python `subprocess` safely.

Rules:

- Use argument lists rather than shell command strings.
- Do not use `shell=True` with user-controlled input.
- Validate paths and arguments.
- Handle missing scripts and permission errors.
- Handle SSH failures and timeouts.
- Capture standard output and standard error.
- Return success only after verifying the script's exit status and results.

---

## 5. Project folder responsibilities

Existing root folders:

- `backend/` — Flask application and API modules.
- `frontend/` — HTML, CSS and JavaScript.
- `scripts/` — Krish's Bash scripts.
- `metadata/` — Persistent backup metadata.
- `logs/` — Application and backup logs.
- `docs/` — Project documentation and API contract.

Do not independently change the shared project structure without team agreement.

---

## 6. Teacher's mandatory requirements

The integrated application must support:

1. Automated backups for at least three user-selected directories.
2. Full and incremental backup operations.
3. Detection of new, modified and deleted files.
4. Remote backup through SSH and rsync using user-entered IP/hostname.
5. User-configurable backup date, time and frequency.
6. At least five timestamped backup versions.
7. Metadata containing timestamp, backup size and changed-file count.
8. Web-based backup history and file preview.
9. Restoration of at least three previous versions.
10. Restoration of any selected timestamped version, not only the latest.

---

## 7. Integration rules

- Ishu owns the frontend.
- Garima owns the Flask backend.
- Krish owns the Bash backup engine.
- API request and response formats must remain consistent across all three components.
- Any proposed contract changes must be communicated to the other two members first.
- Do not duplicate another member's implementation.
- Test the integrated system rather than assuming individual modules work together.

**Document status:** Proposed Version 1.0. API and script details must be confirmed by the three team members before final integration.