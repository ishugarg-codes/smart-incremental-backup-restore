// =====================================
// 1. SIDEBAR NAVIGATION
// =====================================

const navigationLinks = document.querySelectorAll(".nav-link");

const pageTitle = document.getElementById("pageTitle");
const pageDescription = document.getElementById("pageDescription");

const pageDetails = {
    "dashboard": {
        title: "Dashboard",
        description: "Welcome to your backup management system."
    },

    "create-backup": {
        title: "Create Backup",
        description: "Configure and start a new backup."
    },

    "schedule-backup": {
        title: "Schedule Backup",
        description: "Manage your automated backup schedules."
    },

    "backup-history": {
        title: "Backup History",
        description: "View your previous backup versions."
    },

    "file-changes": {
        title: "File Changes",
        description: "Track added, modified and deleted files."
    },

    "restore-backup": {
        title: "Restore Backup",
        description: "Select a previous backup to restore."
    }
};

navigationLinks.forEach(function (link) {

    link.addEventListener("click", function (event) {

        event.preventDefault();

        navigationLinks.forEach(function (item) {
            item.classList.remove("active");
        });

        this.classList.add("active");

        const selectedPage = this.dataset.page;
        const details = pageDetails[selectedPage];

        pageTitle.textContent = details.title;
        pageDescription.textContent = details.description;

const allPages = document.querySelectorAll(".page-section");

allPages.forEach(function (page) {
    page.hidden = true;
});

const pageSections = {
    "dashboard": "dashboardPage",
    "create-backup": "createBackupPage",
    "schedule-backup": "scheduleBackupPage",
    "backup-history": "backupHistoryPage",
    "file-changes": "fileChangesPage",
    "restore-backup": "restoreBackupPage"
};

const selectedSection = document.getElementById(
    pageSections[selectedPage]
);

if (selectedSection) {
    document.querySelectorAll(".page-section").forEach(function (page) {
        page.hidden = true;
    });

    selectedSection.hidden = false;
}

if (selectedSection) {
    selectedSection.hidden = false;
}


        console.log("Opened section:", selectedPage);

    });

});


// =====================================
// 2. QUICK ACTION BUTTONS
// =====================================

const createBackupBtn = document.getElementById("createBackupBtn");
const scheduleBackupBtn = document.getElementById("scheduleBackupBtn");
const restoreBackupBtn = document.getElementById("restoreBackupBtn");

createBackupBtn.addEventListener("click", function () {

    const createBackupLink = document.querySelector(
        '.nav-link[data-page="create-backup"]'
    );

    if (createBackupLink) {
        createBackupLink.click();
    }

});

scheduleBackupBtn.addEventListener("click", function () {

    const scheduleBackupLink = document.querySelector(
        '.nav-link[data-page="schedule-backup"]'
    );

    if (scheduleBackupLink) {
        scheduleBackupLink.click();
    }

});

restoreBackupBtn.addEventListener("click", function () {

    const restoreBackupLink = document.querySelector(
        '.nav-link[data-page="restore-backup"]'
    );

    if (restoreBackupLink) {
        restoreBackupLink.click();
    }

});


// =====================================
// 3. FLASK BACKEND CONNECTION
// =====================================


// =====================================
// 3. FLASK BACKEND CONNECTION
// =====================================

const systemStatus = document.querySelector(".system-status");

async function checkBackendConnection() {
    try {
        const response = await fetch("/api/health");

        if (!response.ok) {
            throw new Error("Backend server returned an error");
        }

        const data = await response.json();

        if (data.status !== "success") {
            throw new Error("Unexpected backend response");
        }

        systemStatus.innerHTML = `
            <span class="status-dot"></span>
            Backend Connected
        `;

    } catch (error) {
        console.error("Backend connection failed:", error);

        systemStatus.innerHTML = `
            <span class="status-dot" style="background-color: #dc4545;"></span>
            Backend Offline
        `;
    }
}


// =====================================
// 4. LOAD DASHBOARD STATISTICS
// =====================================

async function loadDashboardStats() {
    try {
        const response = await fetch("/api/stats");

        if (!response.ok) {
            throw new Error("Could not fetch dashboard statistics");
        }

        const data = await response.json();

        document.getElementById("totalBackups").textContent =
            data.total_backups;

        document.getElementById("successfulBackups").textContent =
            data.successful_backups;

        document.getElementById("failedBackups").textContent =
            data.failed_backups;

        const storageGB = data.storage_used_bytes / (1024 ** 3);

        document.getElementById("storageUsed").textContent =
            storageGB.toFixed(3) + " GB";

    } catch (error) {
        console.error("Dashboard statistics error:", error);
    }
}


// =====================================
// 5. LOAD RECENT BACKUP ACTIVITY
// =====================================

async function loadRecentActivity() {
    try {
        const response = await fetch("/api/backups");

        if (!response.ok) {
            throw new Error("Could not fetch backup history");
        }

        const data = await response.json();

        const tableBody = document.getElementById("backupTableBody");

        tableBody.innerHTML = "";

        if (data.backups.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="5" class="empty-message">
                        No backup records available yet.
                    </td>
                </tr>
            `;
            return;
        }

        data.backups.slice(0, 5).forEach(function (backup) {
            const row = document.createElement("tr");

            const source = Array.isArray(backup.source_paths)
                ? backup.source_paths.join(", ")
                : "Not available";

            const values = [
                backup.backup_id || "N/A",
                source,
                backup.destination_type || "Not available",
                backup.timestamp || "N/A",
                backup.status || "Unknown"
            ];

            values.forEach(function (value) {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });

    } catch (error) {
        console.error("Recent activity error:", error);
    }
}


// =====================================
// 6. INITIAL DASHBOARD LOAD
// =====================================

checkBackendConnection();
loadDashboardStats();
loadRecentActivity();


// =====================================
// 7. LOAD BACKUP HISTORY
// =====================================

async function loadBackupHistory() {
    const tableBody = document.getElementById("historyTableBody");
    const message = document.getElementById("historyMessage");

    try {
        const response = await fetch("/api/backups");

        if (!response.ok) {
            throw new Error("Could not load backup history");
        }

        const data = await response.json();

        tableBody.innerHTML = "";

        if (!data.backups || data.backups.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="7" class="empty-message">
                        No backup history available yet.
                    </td>
                </tr>
            `;

            if (message) {
                message.textContent = "";
            }

            return;
        }

        data.backups.forEach(function (backup) {
            const row = document.createElement("tr");

            const source = Array.isArray(backup.source_paths)
                ? backup.source_paths.join(", ")
                : backup.source_path || "N/A";

            const sizeBytes = Number(backup.backup_size_bytes || 0);

            const sizeMB = (sizeBytes / (1024 * 1024)).toFixed(2);

            const timestamp = backup.timestamp
                ? new Date(backup.timestamp).toLocaleString()
                : "N/A";

            const values = [
                backup.backup_id || "N/A",
                source,
                backup.backup_type || "N/A",
                timestamp,
                sizeMB + " MB",
                backup.changed_file_count ?? 0,
                backup.status || "Unknown"
            ];

            values.forEach(function (value) {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });

        if (message) {
            message.textContent = "";
        }

    } catch (error) {
        console.error("Backup history error:", error);

        if (message) {
            message.textContent = "Unable to load backup history.";
        }
    }
}


// Load backup history when the application opens
loadBackupHistory();


// =====================================
// 8. FILE CHANGES AND BACKUP FILES
// =====================================

// Load backup versions into the dropdown
async function loadBackupOptions() {
    const dropdown = document.getElementById("changesBackupSelect");

    if (!dropdown) return;

    try {
        const response = await fetch("/api/backups");

        if (!response.ok) {
            throw new Error("Could not load backups");
        }

        const data = await response.json();

        dropdown.innerHTML =
            '<option value="">Select a backup version</option>';

        (data.backups || []).forEach(function (backup) {
            const option = document.createElement("option");

            option.value = backup.backup_id;
            option.textContent =
                backup.backup_id + " - " + (backup.timestamp || "Unknown date");

            dropdown.appendChild(option);
        });

        if (!data.backups || data.backups.length === 0) {
            dropdown.innerHTML =
                '<option value="">No backup versions available</option>';
        }

    } catch (error) {
        console.error("Backup options error:", error);
        dropdown.innerHTML =
            '<option value="">Unable to load backups</option>';
    }
}


// Load added, modified, deleted and unchanged files
async function loadFileChanges(backupId) {
    const tableBody = document.getElementById("fileChangesTableBody");
    const message = document.getElementById("changesMessage");

    try {
        const response = await fetch(
            `/api/backups/${encodeURIComponent(backupId)}/changes`
        );

        if (!response.ok) {
            throw new Error("Could not load file changes");
        }

        const data = await response.json();
        const changes = data.changes || {};

        const categories = [
            { name: "Added", files: changes.added || [], id: "addedCount" },
            { name: "Modified", files: changes.modified || [], id: "modifiedCount" },
            { name: "Deleted", files: changes.deleted || [], id: "deletedCount" },
            { name: "Unchanged", files: changes.unchanged || [], id: "unchangedCount" }
        ];

        tableBody.innerHTML = "";

        categories.forEach(function (category) {
            document.getElementById(category.id).textContent =
                category.files.length;

            category.files.forEach(function (file) {
                const path = typeof file === "string"
                    ? file
                    : file.relative_path || "N/A";

                const row = document.createElement("tr");

                const fileName = path.split("/").pop();

                const values = [
                    fileName,
                    path,
                    category.name,
                    "Not available"
                ];

                values.forEach(function (value) {
                    const cell = document.createElement("td");
                    cell.textContent = value;
                    row.appendChild(cell);
                });

                tableBody.appendChild(row);
            });
        });

        if (tableBody.children.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="4">No file changes recorded.</td>
                </tr>
            `;
        }

        message.textContent = "File changes loaded successfully.";

    } catch (error) {
        console.error("File changes error:", error);
        message.textContent = "Unable to load file changes.";
    }
}


// Load the files belonging to a selected backup
async function loadBackupFiles(backupId) {
    const tableBody = document.getElementById("backupFilesTableBody");

    try {
        const response = await fetch(
            `/api/backups/${encodeURIComponent(backupId)}/files`
        );

        if (!response.ok) {
            throw new Error("Could not load backup files");
        }

        const data = await response.json();

        tableBody.innerHTML = "";

        if (!data.files || data.files.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="3">No files recorded.</td>
                </tr>
            `;
            return;
        }

        data.files.forEach(function (file) {
            const row = document.createElement("tr");

            const pathCell = document.createElement("td");
            pathCell.textContent = file.relative_path || "N/A";

            const sizeCell = document.createElement("td");
const size = Number(file.size_bytes || 0);

sizeCell.textContent = (size / 1024).toFixed(2) + " KB";

const actionCell = document.createElement("td");

const previewButton = document.createElement("button");
previewButton.textContent = "Preview";
previewButton.type = "button";
previewButton.className = "preview-file-button";
previewButton.dataset.filePath = file.relative_path;
previewButton.dataset.backupId = backupId;

const restoreButton = document.createElement("button");
restoreButton.textContent = "Restore";
restoreButton.type = "button";
restoreButton.className = "restore-file-button";
restoreButton.dataset.filePath = file.relative_path;
restoreButton.dataset.backupId = backupId;

actionCell.appendChild(previewButton);
actionCell.appendChild(restoreButton);

row.appendChild(pathCell);
row.appendChild(sizeCell);
row.appendChild(actionCell);

            tableBody.appendChild(row);
        });

    } catch (error) {
        console.error("Backup files error:", error);

        tableBody.innerHTML = `
            <tr>
                <td colspan="3">Unable to load backup files.</td>
            </tr>
        `;
    }
}


// Handle backup version selection
document.getElementById("changesBackupSelect")
    .addEventListener("change", function () {

        const backupId = this.value;

        if (!backupId) return;

        loadFileChanges(backupId);
        loadBackupFiles(backupId);
    });


// Load available versions when the application starts
loadBackupOptions();

// =====================================
// REMOTE BACKUP FIELD VISIBILITY
// =====================================

const destinationType = document.getElementById("destinationType");
const remoteFields = document.getElementById("remoteFields");

destinationType.addEventListener("change", function () {

    if (this.value === "remote") {
        remoteFields.hidden = false;
    } else {
        remoteFields.hidden = true;
    }

});
const scheduleDestinationType = document.getElementById(
    "scheduleDestinationType"
);

const scheduleRemoteFields = document.getElementById(
    "scheduleRemoteFields"
);

scheduleDestinationType.addEventListener("change", function () {
    scheduleRemoteFields.hidden = this.value !== "remote";
});

// =====================================
// 9. CREATE BACKUP FORM SUBMISSION
// =====================================

const backupForm = document.getElementById("backupForm");

if (backupForm) {

    backupForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const message = document.getElementById("backupMessage");

        const sourcePaths = document.getElementById("sourcePath").value
    .split("\n")
    .map(function (path) {
        return path.trim();
    })
    .filter(function (path) {
        return path !== "";
    });

const backupType = document.getElementById("backupType").value;
const destinationType = document.getElementById("destinationType").value;
const destinationPath = document.getElementById("destinationPath").value.trim();

const requestData = {
    source_paths: sourcePaths,
    backup_type: backupType,
    destination_type: destinationType,
    destination_path: destinationPath
};
       

        if (destinationType === "remote") {
            requestData.remote_host =
                document.getElementById("remoteHost").value.trim();

            requestData.remote_username =
                document.getElementById("remoteUsername").value.trim();
        }

        if (sourcePaths.length === 0 || !destinationPath) {
            message.textContent = "Please enter at least one source directory and a destination path.";
            return;
        }

        if (sourcePaths.length > 3) {
            message.textContent = "You can select a maximum of 3 source directories.";
            return;
        }

        const submitButton = backupForm.querySelector(
            'button[type="submit"]'
        );

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Creating Backup...";
        }

        message.textContent = "Backup is being created. Please wait...";

        try {

            const response = await fetch("/api/backups", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(requestData)
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || "Backup creation failed.");
            }

            const backupIds = data.backups
                .map(function (backup) {
                    return backup.backup_id;
                })
                .join(", ");

            message.textContent =
                "Success! Backup created: " + backupIds;

            // Refresh dashboard and backup information.
            await Promise.all([
                loadDashboardStats(),
                loadRecentActivity(),
                loadBackupHistory(),
                loadBackupOptions()
            ]);

            backupForm.reset();

            // Hide remote fields after resetting the form.
            remoteFields.hidden = true;

        } catch (error) {

            console.error("Create backup error:", error);

            message.textContent = "Error: " + error.message;

        } finally {

            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = "Create Backup";
            }

        }

    });

}


// =====================================
// 10. SCHEDULE BACKUP FORM
// =====================================

const scheduleForm = document.getElementById("scheduleForm");
const scheduleMessage = document.getElementById("scheduleMessage");

if (scheduleForm) {
    const scheduleList = document.createElement("div");
    scheduleList.id = "scheduleList";
    scheduleForm.insertAdjacentElement("afterend", scheduleList);

    async function loadSchedules() {
        try {
            const response = await fetch("/api/schedules");
            const result = await response.json();

            scheduleList.replaceChildren();

            if (!response.ok || !Array.isArray(result.schedules)) {
                scheduleList.textContent = "Could not load schedules.";
                return;
            }

            if (result.schedules.length === 0) {
                scheduleList.textContent = "No scheduled backups yet.";
                return;
            }

            const heading = document.createElement("h3");
            heading.textContent = "Your Scheduled Backups";
            scheduleList.appendChild(heading);

            result.schedules.forEach(schedule => {
                const item = document.createElement("div");
                item.className = "schedule-item";

                const details = document.createElement("p");
                details.textContent =
                    `${schedule.schedule_id} | ` +
                    `${schedule.frequency} | ` +
                    `${schedule.start_date} at ${schedule.time} | ` +
                    `${schedule.source_paths.join(", ")}`;

                const destination = document.createElement("p");
                destination.textContent =
                    `Destination: ${schedule.destination_path}`;

                const deleteButton = document.createElement("button");
                deleteButton.type = "button";
                deleteButton.textContent = "Delete Schedule";

                deleteButton.addEventListener("click", async () => {
                    if (!confirm("Delete this scheduled backup?")) return;

                    try {
                        const deleteResponse = await fetch(
                            `/api/schedules/${encodeURIComponent(schedule.schedule_id)}`,
                            { method: "DELETE" }
                        );

                        const deleteResult = await deleteResponse.json();

                        if (!deleteResponse.ok) {
                            throw new Error(deleteResult.message || "Delete failed");
                        }

                        scheduleMessage.textContent = deleteResult.message;
                        await loadSchedules();
                    } catch (error) {
                        scheduleMessage.textContent = error.message;
                    }
                });

                item.append(details, destination, deleteButton);
                scheduleList.appendChild(item);
            });
        } catch (error) {
            scheduleList.textContent = "Could not connect to the backend.";
        }
    }

    scheduleForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const sourcePath =
            document.getElementById("scheduleSource").value.trim();

        const destinationType =
            document.getElementById("scheduleDestinationType").value;

        const destinationPath =
            document.getElementById("scheduleDestination").value.trim();

        const frequency =
            document.getElementById("scheduleFrequency").value;

        const startDate =
            document.getElementById("scheduleDate").value;

        const scheduleTime =
            document.getElementById("scheduleTime").value;

        if (!sourcePath || !destinationPath || !startDate || !scheduleTime) {
            scheduleMessage.textContent = "Please complete all required fields.";
            return;
        }

        const submitButton = scheduleForm.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;
        submitButton.textContent = "Saving...";

        try {
            const response = await fetch("/api/schedules", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    source_paths: [sourcePath],
                    destination_type: destinationType,
                    destination_path: destinationPath,
                    frequency: frequency,
                    start_date: startDate,
                    time: scheduleTime
                })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || "Could not create schedule");
            }

            scheduleMessage.textContent =
                `${result.message}. Schedule ID: ${result.schedule.schedule_id}`;

            scheduleForm.reset();

            const remoteFields =
                document.getElementById("scheduleRemoteFields");

            if (remoteFields) remoteFields.hidden = true;

            await loadSchedules();

        } catch (error) {
            scheduleMessage.textContent = error.message;
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = "Save Schedule";
        }
    });

    loadSchedules();
}


// =====================================
// RESTORE BACKUP FUNCTIONALITY
// =====================================

const restoreForm = document.getElementById("restoreForm");
const restoreVersionSelect = document.getElementById("restoreBackupVersion");
const restoreDestinationInput = document.getElementById("restoreDestination");
const restoreMessage = document.getElementById("restoreMessage");

// Load available backup versions into dropdown
async function loadRestoreVersions() {
    try {
        const response = await fetch("/api/backups");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Could not load backup versions.");
        }

        restoreVersionSelect.innerHTML =
            '<option value="">Select a backup version</option>';

        data.backups.forEach(backup => {
            const option = document.createElement("option");

            option.value = backup.backup_id;

            option.textContent =
                `${backup.timestamp} | ${backup.backup_type.toUpperCase()} | ${backup.backup_id}`;

            restoreVersionSelect.appendChild(option);
        });

    } catch (error) {
        console.error("Restore versions error:", error);
        restoreMessage.textContent = "Error loading backups: " + error.message;
    }
}

// Submit restore request
if (restoreForm) {
    restoreForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const backupId = restoreVersionSelect.value;
        const destination = restoreDestinationInput.value.trim();

        if (!backupId || !destination) {
            restoreMessage.textContent =
                "Please select a backup version and enter a destination.";
            return;
        }

        const confirmed = confirm(
            "Restore the selected backup to:\n" + destination +
            "\n\nThe destination must be an empty directory. Continue?"
        );

        if (!confirmed) return;

        const submitButton = restoreForm.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;
        submitButton.textContent = "Restoring...";

        restoreMessage.textContent = "Restore in progress. Please wait...";

        try {
            const response = await fetch("/api/restore", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    backup_id: backupId,
                    restore_destination: destination
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || "Restore failed.");
            }

            restoreMessage.textContent =
                "Success! Backup restored to: " + data.restore_destination;

            restoreDestinationInput.value = "";

        } catch (error) {
            console.error("Restore error:", error);
            restoreMessage.textContent = "Error: " + error.message;

        } finally {
            submitButton.disabled = false;
            submitButton.textContent = "Restore Selected Backup";
        }
    });
}

// Load versions when the page opens
loadRestoreVersions();
// =====================================
// FILE PREVIEW
// =====================================

document.getElementById("backupFilesTableBody")
    .addEventListener("click", async function (event) {

        const previewButton = event.target.closest(".preview-file-button");
const restoreButton = event.target.closest(".restore-file-button");

if (restoreButton) {
    const backupId = restoreButton.dataset.backupId;
    const filePath = restoreButton.dataset.filePath;

    const destination = prompt(
        "Enter an empty destination directory for this file:"
    );

    if (!destination || !destination.trim()) return;

    if (!confirm("Restore " + filePath + " to " + destination + "?")) {
        return;
    }

    try {
        const response = await fetch("/api/restore", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                backup_id: backupId,
                restore_destination: destination.trim(),
                file_path: filePath
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "File restore failed.");
        }

        alert("File restored successfully!");

    } catch (error) {
        alert("Restore error: " + error.message);
    }

    return;
}

if (!previewButton) return;

const button = previewButton;

        const backupId = button.dataset.backupId;
        const filePath = button.dataset.filePath;

        const preview = document.getElementById("backupFilePreview");
        const message = document.getElementById("filePreviewMessage");

        message.textContent = "Loading file preview...";
        preview.textContent = "";

        try {
            const response = await fetch(
                `/api/backups/${encodeURIComponent(backupId)}/preview?path=${encodeURIComponent(filePath)}`
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.message || data.error || "Preview failed"
                );
            }

            preview.textContent = data.content;

            message.textContent = data.is_text
                ? "Preview: " + data.relative_path
                : "Binary file: " + data.relative_path;

        } catch (error) {
            preview.textContent = "Preview unavailable.";
            message.textContent = error.message;
        }
    });