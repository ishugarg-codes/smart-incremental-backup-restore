from pathlib import Path
import json
import re
import subprocess
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
METADATA_DIR = PROJECT_ROOT / "metadata"

BACKUPS_FILE = METADATA_DIR / "backups.json"
SCHEDULES_FILE = METADATA_DIR / "schedules.json"

SCRIPTS_DIR = PROJECT_ROOT / "scripts"
BACKUP_SCRIPT = SCRIPTS_DIR / "backup.sh"
CHANGES_SCRIPT = SCRIPTS_DIR / "changes.sh"
RESTORE_SCRIPT = SCRIPTS_DIR / "restore.sh"

METADATA_DIR.mkdir(parents=True, exist_ok=True)


def save_backup_records(backups):
    """Save backup metadata safely."""
    temporary_file = BACKUPS_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump({"backups": backups}, file, indent=4)

    temporary_file.replace(BACKUPS_FILE)


def parse_changes(output):
    """Convert changes.sh output into structured metadata."""
    changes = {
        "added": [],
        "modified": [],
        "deleted": [],
        "unchanged": []
    }

    labels = {
        "NEW": "added",
        "MODIFIED": "modified",
        "DELETED": "deleted",
        "UNCHANGED": "unchanged"
    }

    for line in output.splitlines():
        match = re.match(
            r"^\[(NEW|MODIFIED|DELETED|UNCHANGED)\]\s+(.+)$",
            line
        )

        if match:
            category = labels[match.group(1)]
            changes[category].append(match.group(2).strip())

    return changes


def get_snapshot_files(snapshot_path):
    """Collect files and calculate the snapshot's logical size."""
    files = []
    total_size = 0

    for path in snapshot_path.rglob("*"):
        if not path.is_file() or path.name == ".complete":
            continue

        size = path.stat().st_size
        relative_path = str(path.relative_to(snapshot_path))

        files.append({
            "relative_path": relative_path,
            "size_bytes": size
        })

        total_size += size

    return files, total_size

# =====================================
# METADATA HELPERS
# =====================================

def load_json_records(file_path, key):
    if not file_path.exists():
        return []

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = data.get(key, [])

    if not isinstance(records, list):
        raise ValueError(f"Invalid {key} metadata format")

    return records


def load_backup_records():
    return load_json_records(BACKUPS_FILE, "backups")


def find_backup(backup_id):
    for backup in load_backup_records():
        if isinstance(backup, dict) and backup.get("backup_id") == backup_id:
            return backup
    return None


def error_response(message, error_code, status_code):
    return jsonify({
        "status": "error",
        "message": message,
        "error_code": error_code
    }), status_code


# =====================================
# FRONTEND ROUTES
# =====================================

@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# =====================================
# HEALTH AND DASHBOARD STATISTICS
# =====================================

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "success",
        "message": "Backend is connected successfully"
    })


@app.route("/api/stats", methods=["GET"])
def stats():
    try:
        backups = load_backup_records()

        successful = sum(
            1 for b in backups
            if isinstance(b, dict) and b.get("status") == "success"
        )

        failed = sum(
            1 for b in backups
            if isinstance(b, dict) and b.get("status") == "failed"
        )

        size = sum(
            b.get("backup_size_bytes", 0) or 0
            for b in backups if isinstance(b, dict)
        )

        return jsonify({
            "status": "success",
            "total_backups": len(backups),
            "successful_backups": successful,
            "failed_backups": failed,
            "storage_used_bytes": size
        })

    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read backup metadata",
            "BACKUP_METADATA_ERROR", 500
        )


# =====================================
# BACKUP HISTORY AND DETAILS
# =====================================

@app.route("/api/backups", methods=["GET"])
def get_backups():
    try:
        backups = load_backup_records()

        summaries = []

        for backup in backups:
            if not isinstance(backup, dict):
                continue

            summaries.append({
                "backup_id": backup.get("backup_id"),
                "source_paths": backup.get("source_paths", []),
                "backup_type": backup.get("backup_type"),
                "destination_type": backup.get("destination_type"),
                "timestamp": backup.get("timestamp"),
                "backup_size_bytes": backup.get("backup_size_bytes", 0),
                "changed_file_count": backup.get("changed_file_count", 0),
                "status": backup.get("status")
            })

        return jsonify({
            "status": "success",
            "total_backups": len(summaries),
            "backups": summaries
        })

    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read backup metadata",
            "BACKUP_METADATA_ERROR", 500
        )


@app.route("/api/backups/<backup_id>", methods=["GET"])
def get_backup_details(backup_id):
    try:
        backup = find_backup(backup_id)
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read backup metadata",
            "BACKUP_METADATA_ERROR", 500
        )

    if backup is None:
        return error_response("Backup not found", "BACKUP_NOT_FOUND", 404)

    return jsonify({"status": "success", "backup": backup})


@app.route("/api/backups/<backup_id>/changes", methods=["GET"])
def get_backup_changes(backup_id):
    try:
        backup = find_backup(backup_id)
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read backup metadata",
            "BACKUP_METADATA_ERROR", 500
        )

    if backup is None:
        return error_response("Backup not found", "BACKUP_NOT_FOUND", 404)

    changes = backup.get("changes", {})

    return jsonify({
        "status": "success",
        "backup_id": backup_id,
        "changes": {
            key: changes.get(key, [])
            for key in ("added", "modified", "deleted", "unchanged")
        }
    })


@app.route("/api/backups/<backup_id>/files", methods=["GET"])
def get_backup_files(backup_id):
    try:
        backup = find_backup(backup_id)
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read backup metadata",
            "BACKUP_METADATA_ERROR", 500
        )

    if backup is None:
        return error_response("Backup not found", "BACKUP_NOT_FOUND", 404)

    file_list = []

    for item in backup.get("files", []):
        if not isinstance(item, dict):
            continue

        relative_path = item.get("relative_path", "")
        path = Path(relative_path)

        if not relative_path or path.is_absolute() or ".." in path.parts:
            continue

        file_list.append({
            "filename": path.name,
            "relative_path": relative_path,
            "size_bytes": item.get("size_bytes", 0)
        })

    return jsonify({
        "status": "success",
        "backup_id": backup_id,
        "total_files": len(file_list),
        "files": file_list
    })


# =====================================
# PREVIEW BACKUP FILE
# =====================================

@app.route("/api/backups/<backup_id>/preview", methods=["GET"])
def preview_backup_file(backup_id):
    relative_path = request.args.get("path", "")

    try:
        backup = find_backup(backup_id)

        if backup is None:
            return error_response(
                "Backup not found", "BACKUP_NOT_FOUND", 404
            )

        snapshot_path = Path(
            backup.get("destination_path", "")
        ).resolve()

        if (
            not snapshot_path.is_dir()
            or not (snapshot_path / ".complete").is_file()
        ):
            return error_response(
                "Backup is missing or incomplete",
                "BACKUP_INVALID", 400
            )

        file_path_relative = Path(relative_path)

        if (
            not relative_path
            or file_path_relative.is_absolute()
            or ".." in file_path_relative.parts
        ):
            return error_response(
                "Invalid file path", "INVALID_PATH", 400
            )

        file_path = (snapshot_path / file_path_relative).resolve()

        # Ensure the requested file stays inside this snapshot
        file_path.relative_to(snapshot_path)

        if not file_path.is_file():
            return error_response(
                "File not found in backup", "FILE_NOT_FOUND", 404
            )

        if file_path.stat().st_size > 65536:
            return error_response(
                "File is too large to preview (maximum 64 KB)",
                "FILE_TOO_LARGE", 400
            )

        file_content = file_path.read_bytes()

        try:
            content = file_content.decode("utf-8")
            is_text = True
        except UnicodeDecodeError:
            content = "This is a binary file and cannot be previewed as text."
            is_text = False

        return jsonify({
            "status": "success",
            "backup_id": backup_id,
            "relative_path": relative_path,
            "content": content,
            "is_text": is_text
        })

    except ValueError:
        return error_response(
            "Invalid file path", "INVALID_PATH", 400
        )

    except (OSError, json.JSONDecodeError, TypeError) as error:
        return error_response(
            f"Could not preview file: {error}",
            "PREVIEW_ERROR", 500
        )


# =====================================
# CREATE BACKUP
# =====================================

@app.route("/api/backups", methods=["POST"])
def create_backup():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Valid JSON request required", "INVALID_JSON", 400
        )

    source_paths = data.get("source_paths")
    backup_type = data.get("backup_type")
    destination_type = data.get("destination_type")
    destination_path = data.get("destination_path")

    if not isinstance(source_paths, list) or not source_paths:
        return error_response(
            "At least one source path is required",
            "VALIDATION_ERROR", 400
        )

    if not all(isinstance(p, str) and p.strip() for p in source_paths):
        return error_response(
            "All source paths must be valid strings",
            "VALIDATION_ERROR", 400
        )

    if backup_type not in ["full", "incremental"]:
        return error_response(
            "Backup type must be full or incremental",
            "VALIDATION_ERROR", 400
        )

    if destination_type not in ["local", "remote"]:
        return error_response(
            "Destination type must be local or remote",
            "VALIDATION_ERROR", 400
        )

    if not isinstance(destination_path, str) or not destination_path.strip():
        return error_response(
            "Destination path is required",
            "VALIDATION_ERROR", 400
        )

    if destination_type == "remote":
        return error_response(
            "Remote SSH backup integration is not implemented yet",
            "REMOTE_NOT_CONFIGURED", 501
        )

    # Check that both scripts exist.
    if not BACKUP_SCRIPT.is_file() or not CHANGES_SCRIPT.is_file():
        return error_response(
            "Backup or change-detection script is missing",
            "SCRIPT_NOT_FOUND", 500
        )

    # Validate all source directories.
    validated_sources = []

    for source in source_paths:
        source_dir = Path(source).expanduser().resolve()

        if not source_dir.is_dir():
            return error_response(
                f"Source directory does not exist: {source}",
                "SOURCE_NOT_FOUND", 400
            )

        if source_dir in validated_sources:
            return error_response(
                "Duplicate source directories are not allowed",
                "VALIDATION_ERROR", 400
            )

        validated_sources.append(source_dir)

    destination_root = Path(destination_path).expanduser().resolve()

    try:
        destination_root.mkdir(parents=True, exist_ok=True)

        all_created_backups = []

        for index, source_dir in enumerate(validated_sources, start=1):

            # Give each source directory its own snapshot series.
            source_backup_root = (
                destination_root /
                f"source_{index}_{source_dir.name}"
            )

            source_backup_root.mkdir(parents=True, exist_ok=True)

            # Detect changes BEFORE creating the new snapshot.
            changes_result = subprocess.run(
                [
                    "bash",
                    str(CHANGES_SCRIPT),
                    str(source_dir),
                    str(source_backup_root)
                ],
                capture_output=True,
                text=True,
                timeout=600
            )

            if changes_result.returncode != 0:
                return error_response(
                    changes_result.stderr.strip()
                    or changes_result.stdout.strip()
                    or "File change detection failed",
                    "CHANGE_DETECTION_FAILED", 500
                )

            changes = parse_changes(changes_result.stdout)

            # Execute the selected backup mode.
            backup_result = subprocess.run(
                [
                    "bash",
                    str(BACKUP_SCRIPT),
                    str(source_dir),
                    str(source_backup_root),
                    backup_type
                ],
                capture_output=True,
                text=True,
                timeout=600
            )

            if backup_result.returncode != 0:
                return error_response(
                    backup_result.stderr.strip()
                    or backup_result.stdout.strip()
                    or "Backup operation failed",
                    "BACKUP_EXECUTION_FAILED", 500
                )

            # Read the actual snapshot ID from script output.
            id_match = re.search(
                r"Backup ID:\s*(snapshot_[A-Za-z0-9_]+)",
                backup_result.stdout
            )

            if not id_match:
                return error_response(
                    "Backup completed but its ID could not be identified",
                    "BACKUP_ID_ERROR", 500
                )

            backup_id = id_match.group(1)
            snapshot_path = source_backup_root / backup_id

            if not snapshot_path.is_dir() or not (
                snapshot_path / ".complete"
            ).is_file():
                return error_response(
                    "Backup snapshot is missing or incomplete",
                    "BACKUP_INCOMPLETE", 500
                )

            files, total_size = get_snapshot_files(snapshot_path)

            changed_count = (
                len(changes["added"])
                + len(changes["modified"])
                + len(changes["deleted"])
            )

            backup_record = {
                "backup_id": backup_id,
                "source_paths": [str(source_dir)],
                "backup_type": backup_type,
                "destination_type": "local",
                "destination_path": str(snapshot_path),
                "timestamp": datetime.now().astimezone().isoformat(
                    timespec="seconds"
                ),
                "backup_size_bytes": total_size,
                "changed_file_count": changed_count,
                "status": "success",
                "changes": changes,
                "files": files
            }

            # Save each successful source backup immediately.
            backups = load_backup_records()
            backups.append(backup_record)
            save_backup_records(backups)

            all_created_backups.append(backup_record)

        return jsonify({
            "status": "success",
            "message": "Backup completed successfully",
            "total_backups_created": len(all_created_backups),
            "backups": all_created_backups
        }), 201

    except subprocess.TimeoutExpired:
        return error_response(
            "Backup operation timed out",
            "BACKUP_TIMEOUT", 500
        )

    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        return error_response(
            f"Could not complete backup: {error}",
            "BACKUP_ERROR", 500
        )


# =====================================
# RESTORE BACKUP
# =====================================

@app.route("/api/restore", methods=["POST"])
def restore_backup():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "A valid JSON request body is required",
            "INVALID_JSON", 400
        )

    backup_id = data.get("backup_id")
    destination = data.get("restore_destination")
    file_path = data.get("file_path")

    if not isinstance(backup_id, str) or not re.fullmatch(
        r"snapshot_[0-9]{8}_[0-9]{6}_[0-9]+", backup_id
    ):
        return error_response(
            "A valid backup_id is required",
            "VALIDATION_ERROR", 400
        )

    if not isinstance(destination, str) or not destination.strip():
        return error_response(
            "restore_destination is required",
            "VALIDATION_ERROR", 400
        )

    try:
        backup = find_backup(backup_id)

        if backup is None:
            return error_response(
                "Selected backup not found",
                "BACKUP_NOT_FOUND", 404
            )

        snapshot_path = Path(
            backup.get("destination_path", "")
        ).resolve()

        if (
            not snapshot_path.is_dir()
            or not (snapshot_path / ".complete").is_file()
        ):
            return error_response(
                "Selected backup is missing or incomplete",
                "BACKUP_INVALID", 400
            )

        # Validate an individual file if one was selected
        if file_path is not None:
            if not isinstance(file_path, str) or not file_path.strip():
                return error_response(
                    "Invalid file path",
                    "INVALID_PATH", 400
                )

            relative_file = Path(file_path)

            if relative_file.is_absolute() or ".." in relative_file.parts:
                return error_response(
                    "Invalid file path",
                    "INVALID_PATH", 400
                )

            selected_file = (snapshot_path / relative_file).resolve()

            try:
                selected_file.relative_to(snapshot_path)
            except ValueError:
                return error_response(
                    "File is outside the selected backup",
                    "INVALID_PATH", 400
                )

            if not selected_file.is_file():
                return error_response(
                    "Selected file does not exist in this backup",
                    "FILE_NOT_FOUND", 404
                )

        backup_root = snapshot_path.parent.parent

        command = [
            str(RESTORE_SCRIPT),
            backup_id,
            destination.strip(),
            str(backup_root),
            str(snapshot_path)
        ]

        # Fifth script argument selects an individual file
        if file_path is not None:
            command.append(file_path)

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=600,
            check=False
        )

        if result.returncode != 0:
            return error_response(
                result.stderr.strip() or "Restore failed",
                "RESTORE_FAILED", 400
            )

        return jsonify({
            "status": "success",
            "message": (
                "File restored successfully"
                if file_path is not None
                else "Backup restored successfully"
            ),
            "backup_id": backup_id,
            "file_path": file_path,
            "restore_destination": destination.strip(),
            "output": result.stdout
        }), 200

    except subprocess.TimeoutExpired:
        return error_response(
            "Restore operation timed out",
            "RESTORE_TIMEOUT", 500
        )

    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        return error_response(
            f"Could not restore backup: {error}",
            "RESTORE_ERROR", 500
        )

# =====================================
# BACKUP SCHEDULES
# =====================================

def save_schedule_records(schedules):
    temporary_file = SCHEDULES_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump({"schedules": schedules}, file, indent=4)

    temporary_file.replace(SCHEDULES_FILE)


def read_user_crontab():
    result = subprocess.run(
        ["crontab", "-l"],
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "Could not read crontab")

    return result.stdout.splitlines()


def write_user_crontab(lines):
    result = subprocess.run(
        ["crontab", "-"],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not update crontab")


def remove_cron_job(schedule_id):
    marker = f"SMART_BACKUP_SCHEDULE:{schedule_id}"
    lines = read_user_crontab()
    updated_lines = [
        line for line in lines if marker not in line
    ]
    write_user_crontab(updated_lines)


def register_cron_job(schedule):
    schedule_id = schedule["schedule_id"]
    marker = f"SMART_BACKUP_SCHEDULE:{schedule_id}"

    # Remove an older entry for this same schedule, if present.
    lines = [
        line for line in read_user_crontab()
        if marker not in line
    ]

    hour, minute = schedule["time"].split(":")
    start = datetime.strptime(
        schedule["start_date"], "%Y-%m-%d"
    )

    if schedule["frequency"] == "daily":
        day_of_month = "*"
        day_of_week = "*"

    elif schedule["frequency"] == "weekly":
        day_of_month = "*"
        # Python Monday=0; cron Monday=1 and Sunday=0.
        day_of_week = str((start.weekday() + 1) % 7)

    else:
        day_of_month = str(start.day)
        day_of_week = "*"

    python_path = PROJECT_ROOT / ".venv" / "bin" / "python"
    runner_path = SCRIPTS_DIR / "run_scheduled_backup.py"
    log_path = PROJECT_ROOT / "logs" / "scheduled_backups.log"

    cron_line = (
        f"{int(minute)} {int(hour)} {day_of_month} * "
        f"{day_of_week} {python_path} {runner_path} {schedule_id} "
        f">> {log_path} 2>&1 # {marker}"
    )

    lines.append(cron_line)
    write_user_crontab(lines)


@app.route("/api/schedules", methods=["GET"])
def get_schedules():
    try:
        schedules = load_json_records(SCHEDULES_FILE, "schedules")

        return jsonify({
            "status": "success",
            "total_schedules": len(schedules),
            "schedules": schedules
        })

    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return error_response(
            "Could not read schedule data",
            "SCHEDULE_DATA_ERROR",
            500
        )


@app.route("/api/schedules", methods=["POST"])
def create_schedule():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Valid JSON request required", "INVALID_JSON", 400
        )

    source_paths = data.get("source_paths")
    destination_type = data.get("destination_type")
    destination_path = data.get("destination_path")
    frequency = data.get("frequency")
    start_date = data.get("start_date")
    schedule_time = data.get("time")

    if not isinstance(source_paths, list) or not source_paths:
        return error_response(
            "At least one source directory is required",
            "VALIDATION_ERROR", 400
        )

    if not all(isinstance(path, str) and path.strip()
               for path in source_paths):
        return error_response(
            "Invalid source paths", "VALIDATION_ERROR", 400
        )

    if destination_type != "local":
        return error_response(
            "Scheduled remote SSH backups are not implemented yet",
            "REMOTE_NOT_CONFIGURED", 501
        )

    if not isinstance(destination_path, str) or not destination_path.strip():
        return error_response(
            "Destination path is required", "VALIDATION_ERROR", 400
        )

    if frequency not in ["daily", "weekly", "monthly"]:
        return error_response(
            "Frequency must be daily, weekly or monthly",
            "VALIDATION_ERROR", 400
        )

    try:
        parsed_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        datetime.strptime(schedule_time, "%H:%M")
    except (TypeError, ValueError):
        return error_response(
            "Enter a valid start date and time",
            "VALIDATION_ERROR", 400
        )

    if parsed_date < datetime.now().date():
        return error_response(
            "Start date cannot be in the past",
            "VALIDATION_ERROR", 400
        )

    validated_sources = []

    for source in source_paths:
        source_dir = Path(source).expanduser().resolve()

        if not source_dir.is_dir():
            return error_response(
                f"Source directory does not exist: {source}",
                "SOURCE_NOT_FOUND", 400
            )

        if source_dir not in validated_sources:
            validated_sources.append(source_dir)

    destination = Path(destination_path).expanduser().resolve()

    schedule_id = (
        "schedule_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    )

    schedule = {
        "schedule_id": schedule_id,
        "source_paths": [str(path) for path in validated_sources],
        "destination_type": "local",
        "destination_path": str(destination),
        "frequency": frequency,
        "start_date": start_date,
        "time": schedule_time,
        "backup_type": "incremental",
        "status": "active",
        "created_at": datetime.now().isoformat()
    }

    try:
        schedules = load_json_records(SCHEDULES_FILE, "schedules")
        register_cron_job(schedule)

        try:
            schedules.append(schedule)
            save_schedule_records(schedules)
        except Exception:
            remove_cron_job(schedule_id)
            raise

        return jsonify({
            "status": "success",
            "message": "Backup schedule created and registered with Linux cron",
            "schedule": schedule
        }), 201

    except (OSError, RuntimeError, json.JSONDecodeError, ValueError) as error:
        return error_response(
            f"Could not create schedule: {error}",
            "SCHEDULE_CREATION_FAILED",
            500
        )


@app.route("/api/schedules/<schedule_id>", methods=["DELETE"])
def delete_schedule(schedule_id):
    try:
        schedules = load_json_records(SCHEDULES_FILE, "schedules")

        existing = [
            item for item in schedules
            if isinstance(item, dict)
            and item.get("schedule_id") == schedule_id
        ]

        if not existing:
            return error_response(
                "Schedule not found", "SCHEDULE_NOT_FOUND", 404
            )

        remove_cron_job(schedule_id)

        updated = [
            item for item in schedules
            if not (
                isinstance(item, dict)
                and item.get("schedule_id") == schedule_id
            )
        ]

        save_schedule_records(updated)

        return jsonify({
            "status": "success",
            "message": "Schedule and its cron job were removed",
            "schedule_id": schedule_id
        })

    except (json.JSONDecodeError, OSError, ValueError, RuntimeError) as error:
        return error_response(
            f"Could not delete schedule: {error}",
            "SCHEDULE_DATA_ERROR",
            500
        )



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
