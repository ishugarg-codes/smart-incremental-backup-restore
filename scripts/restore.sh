#!/bin/bash

set -euo pipefail

# Smart Backup System - Restore Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

BACKUP_ID="${1:-}"
RESTORE_DIR="${2:-}"
BACKUP_ROOT="${3:-$PROJECT_DIR/backups/local}"
FILE_TO_RESTORE="${5:-}"

if [[ -z "$BACKUP_ID" || -z "$RESTORE_DIR" ]]; then
    echo "Usage: restore.sh BACKUP_ID RESTORE_DIR [BACKUP_ROOT] [SNAPSHOT_PATH] [FILE_PATH]"
    exit 1
fi

# Validate backup ID
if [[ ! "$BACKUP_ID" =~ ^snapshot_[0-9]{8}_[0-9]{6}_[0-9]+$ ]]; then
    echo "Error: Invalid backup ID."
    exit 1
fi

BACKUP_ROOT="$(realpath -m "$BACKUP_ROOT")"
RESTORE_DIR="$(realpath -m "$RESTORE_DIR")"
SELECTED_BACKUP="${4:-$BACKUP_ROOT/$BACKUP_ID}"
SELECTED_BACKUP="$(realpath -e "$SELECTED_BACKUP")"

# Verify backup
if [[ ! -d "$SELECTED_BACKUP" || ! -f "$SELECTED_BACKUP/.complete" ]]; then
    echo "Error: Backup is missing or incomplete."
    exit 1
fi

# Prevent restoring inside backup storage
if [[ "$RESTORE_DIR" == "$BACKUP_ROOT" || "$RESTORE_DIR" == "$BACKUP_ROOT/"* ]]; then
    echo "Error: Restore destination cannot be inside backup storage."
    exit 1
fi

mkdir -p "$RESTORE_DIR"

# Destination must be empty
if [[ -n "$(find "$RESTORE_DIR" -mindepth 1 -print -quit)" ]]; then
    echo "Error: Restore destination must be empty."
    exit 1
fi

echo "======================================"
echo " SMART BACKUP RESTORE"
echo "======================================"
echo "Selected backup: $BACKUP_ID"
echo "Restore target : $RESTORE_DIR"

if [[ -n "$FILE_TO_RESTORE" ]]; then

    # Reject unsafe relative paths
    if [[ "$FILE_TO_RESTORE" == /* || "$FILE_TO_RESTORE" == ".." ||
          "$FILE_TO_RESTORE" == ../* || "$FILE_TO_RESTORE" == */../* ||
          "$FILE_TO_RESTORE" == */.. ]]; then
        echo "Error: Invalid file path."
        exit 1
    fi

    SOURCE_FILE="$(realpath -e "$SELECTED_BACKUP/$FILE_TO_RESTORE")"

    # Ensure file is inside the selected snapshot
    case "$SOURCE_FILE" in
        "$SELECTED_BACKUP"/*) ;;
        *)
            echo "Error: File is outside the selected backup."
            exit 1
            ;;
    esac

    if [[ ! -f "$SOURCE_FILE" ]]; then
        echo "Error: Selected file does not exist."
        exit 1
    fi

    TARGET_FILE="$RESTORE_DIR/$FILE_TO_RESTORE"
    mkdir -p "$(dirname "$TARGET_FILE")"

    rsync -a -- "$SOURCE_FILE" "$TARGET_FILE"

    echo "Restored file: $FILE_TO_RESTORE"

else

    # Restore the complete snapshot
    rsync -a --exclude='/.complete' \
        "$SELECTED_BACKUP/" "$RESTORE_DIR/"

    echo "Restored complete backup."

fi

echo
echo "Restore completed successfully!"
echo "Restored to: $RESTORE_DIR"