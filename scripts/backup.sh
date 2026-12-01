#!/bin/bash

set -euo pipefail

# Smart Backup System - Local Backup Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

SOURCE_DIR="${1:-}"
BACKUP_ROOT="${2:-$PROJECT_DIR/backups/local}"
BACKUP_TYPE="${3:-incremental}"

if [[ "$BACKUP_TYPE" != "full" && "$BACKUP_TYPE" != "incremental" ]]; then
    echo "Error: Backup type must be full or incremental."
    exit 1
fi

if [[ -z "$SOURCE_DIR" ]]; then
    echo "Usage: ./scripts/backup.sh SOURCE_DIR [BACKUP_ROOT] [full|incremental]"
    exit 1
fi

if [[ ! -d "$SOURCE_DIR" ]]; then
    echo "Error: Source directory does not exist."
    exit 1
fi

SOURCE_DIR="$(realpath "$SOURCE_DIR")"
BACKUP_ROOT="$(realpath -m "$BACKUP_ROOT")"

# Prevent backup destination from being inside source
if [[ "$BACKUP_ROOT" == "$SOURCE_DIR" || "$BACKUP_ROOT" == "$SOURCE_DIR/"* ]]; then
    echo "Error: Backup destination cannot be inside source."
    exit 1
fi

# Prevent source from being inside the backup directory
if [[ "$SOURCE_DIR" == "$BACKUP_ROOT" || "$SOURCE_DIR" == "$BACKUP_ROOT/"* ]]; then
    echo "Error: Source cannot be inside backup destination."
    exit 1
fi

if ! command -v rsync >/dev/null 2>&1; then
    echo "Error: rsync is not installed."
    exit 1
fi

mkdir -p "$BACKUP_ROOT"

# Find latest completed snapshot
PREVIOUS_BACKUP=""

while IFS= read -r candidate; do
    if [[ -f "$candidate/.complete" ]]; then
        PREVIOUS_BACKUP="$candidate"
        break
    fi
done < <(
    find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 \
        -type d -name "snapshot_*" | sort -r
)

# Create timestamped snapshot name
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_ID="snapshot_${TIMESTAMP}_$$"
NEW_BACKUP="$BACKUP_ROOT/$BACKUP_ID"

mkdir "$NEW_BACKUP"

echo "======================================"
echo " SMART BACKUP SYSTEM"
echo "======================================"
echo "Source: $SOURCE_DIR"
echo "Backup: $NEW_BACKUP"

# Create backup
if [[ -n "$PREVIOUS_BACKUP" && "$BACKUP_TYPE" == "incremental" ]]; then
    echo "Previous backup found:"
    echo "$PREVIOUS_BACKUP"

    rsync -a \
        --link-dest="$PREVIOUS_BACKUP" \
        "$SOURCE_DIR/" \
        "$NEW_BACKUP/"

else

    echo "Creating full backup..."

    rsync -a \
        "$SOURCE_DIR/" \
        "$NEW_BACKUP/"

fi

# Mark backup as completed
touch "$NEW_BACKUP/.complete"

echo
echo "Backup completed successfully!"
echo "Backup ID: $BACKUP_ID"
echo "Location: $NEW_BACKUP"
