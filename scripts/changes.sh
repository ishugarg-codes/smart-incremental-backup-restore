#!/bin/bash

set -euo pipefail

# Smart Backup System - Change Detection Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

SOURCE_DIR="${1:-}"
BACKUP_ROOT="${2:-$PROJECT_DIR/backups/local}"

if [[ -z "$SOURCE_DIR" ]]; then
    echo "Usage: ./scripts/changes.sh SOURCE_DIR [BACKUP_ROOT]"
    exit 1
fi

if [[ ! -d "$SOURCE_DIR" ]]; then
    echo "Error: Source directory does not exist."
    exit 1
fi

SOURCE_DIR="$(realpath "$SOURCE_DIR")"
BACKUP_ROOT="$(realpath -m "$BACKUP_ROOT")"

if [[ "$BACKUP_ROOT" == "$SOURCE_DIR" || "$BACKUP_ROOT" == "$SOURCE_DIR/"* ]]; then
    echo "Error: Backup directory cannot be inside source."
    exit 1
fi

if [[ "$SOURCE_DIR" == "$BACKUP_ROOT" || "$SOURCE_DIR" == "$BACKUP_ROOT/"* ]]; then
    echo "Error: Source cannot be inside backup directory."
    exit 1
fi

if [[ ! -d "$BACKUP_ROOT" ]]; then
    echo "Error: No backup directory found."
    exit 1
fi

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

if [[ -z "$PREVIOUS_BACKUP" ]]; then
    echo "No completed backup found."
    echo "All current files will be treated as new."
fi

declare -A CURRENT_FILES
declare -A PREVIOUS_FILES

# Calculate SHA-256 hash of current files
while IFS= read -r -d '' file; do
    relative="${file#"$SOURCE_DIR"/}"
    hash="$(sha256sum -- "$file" | cut -d' ' -f1)"
    CURRENT_FILES["$relative"]="$hash"
done < <(
    find "$SOURCE_DIR" -type f -print0
)

# Calculate SHA-256 hash of previous backup files
if [[ -n "$PREVIOUS_BACKUP" ]]; then

    while IFS= read -r -d '' file; do
        relative="${file#"$PREVIOUS_BACKUP"/}"

        # Ignore the completion marker
        [[ "$relative" == ".complete" ]] && continue

        hash="$(sha256sum -- "$file" | cut -d' ' -f1)"
        PREVIOUS_FILES["$relative"]="$hash"
    done < <(
        find "$PREVIOUS_BACKUP" -type f -print0
    )

fi

NEW_COUNT=0
MODIFIED_COUNT=0
DELETED_COUNT=0
UNCHANGED_COUNT=0

echo
echo "======================================"
echo " FILE CHANGE REPORT"
echo "======================================"

# Detect new, modified and unchanged files
for file in "${!CURRENT_FILES[@]}"; do

    if [[ -z "${PREVIOUS_FILES[$file]+x}" ]]; then

        echo "[NEW] $file"
        ((NEW_COUNT+=1))

    elif [[ "${CURRENT_FILES[$file]}" != "${PREVIOUS_FILES[$file]}" ]]; then

        echo "[MODIFIED] $file"
        ((MODIFIED_COUNT+=1))

    else

        echo "[UNCHANGED] $file"
        ((UNCHANGED_COUNT+=1))

    fi

done

# Detect deleted files
for file in "${!PREVIOUS_FILES[@]}"; do

    if [[ -z "${CURRENT_FILES[$file]+x}" ]]; then

        echo "[DELETED] $file"
        ((DELETED_COUNT+=1))

    fi

done

echo
echo "--------------------------------------"
echo "New files       : $NEW_COUNT"
echo "Modified files   : $MODIFIED_COUNT"
echo "Deleted files   : $DELETED_COUNT"
echo "Unchanged files : $UNCHANGED_COUNT"
echo "--------------------------------------"
