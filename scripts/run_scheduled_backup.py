from pathlib import Path
import json
import sys
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent
METADATA_FILE = PROJECT_ROOT / "metadata" / "schedules.json"

sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import app


def main():
    if len(sys.argv) != 2:
        print("Usage: run_scheduled_backup.py SCHEDULE_ID")
        return 1

    schedule_id = sys.argv[1]

    if not METADATA_FILE.exists():
        print("Schedule metadata file not found.")
        return 1

    with METADATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    schedules = data.get("schedules", [])

    schedule = next(
        (
            item for item in schedules
            if item.get("schedule_id") == schedule_id
            and item.get("status") == "active"
        ),
        None
    )

    if schedule is None:
        print(f"Active schedule not found: {schedule_id}")
        return 1

    start_date = datetime.strptime(
        schedule["start_date"], "%Y-%m-%d"
    ).date()

    if datetime.now().date() < start_date:
        print(f"Schedule {schedule_id} has not reached its start date.")
        return 0

    request_data = {
        "source_paths": schedule["source_paths"],
        "backup_type": "incremental",
        "destination_type": "local",
        "destination_path": schedule["destination_path"]
    }

    print(f"Running scheduled backup: {schedule_id}")
    print(f"Time: {datetime.now().isoformat()}")

    with app.test_client() as client:
        response = client.post("/api/backups", json=request_data)

    print("HTTP status:", response.status_code)
    print("Response:", response.get_json())

    if response.status_code >= 400:
        return 1

    print("Scheduled backup completed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
