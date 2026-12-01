# Smart Incremental Backup and Restore System for Linux

A Linux-based backup and restore application that uses Bash scripting, `rsync`, Python Flask, and a web-based dashboard to manage versioned backups.

## 1. Project Overview

The **Smart Incremental Backup and Restore System** is designed to simplify file backup management on Linux systems.

It supports full and incremental backups, maintains timestamped backup versions, detects file changes, and allows users to restore previously created backup versions through a web interface.

The project combines Linux shell scripting with a Flask backend and an HTML, CSS, and JavaScript frontend.

## 2. Features

- **Full Backup:** Creates a complete backup of the selected source directory.
- **Incremental Backup:** Uses `rsync` to store changes while reusing unchanged files from previous snapshots.
- **Version Management:** Maintains timestamped backup versions.
- **File Change Detection:** Identifies new, modified, deleted, and unchanged files using SHA-256 checksums.
- **Backup History:** Displays previous backups with their timestamps, types, sizes, and status.
- **Restore Functionality:** Restores a selected backup version or an individual file.
- **Backup Scheduling:** Allows users to configure automated backups using cron.
- **Web Dashboard:** Provides backup statistics, recent activity, and controls for managing backups.

> **Note:** The current implementation supports local backups. Remote backup through SSH is not included in the completed implementation.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Linux (Kali Linux) | Development and execution environment |
| Bash Shell Scripting | Backup, change detection, and restore operations |
| rsync | Full and incremental backup operations |
| Python | Backend logic and scheduled backup execution |
| Flask | Backend web framework and REST APIs |
| HTML | Frontend structure |
| CSS | Dashboard styling |
| JavaScript | Frontend interactions and API integration |
| JSON | Backup and schedule metadata |
| Cron | Automated backup scheduling |

## 4. Project Structure

```text
smart-backup-system/
│
├── backend/
│   └── app.py
│
├── docs/
│   └── API_CONTRACT.md
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
│
├── metadata/
│   ├── backups.json
│   └── schedules.json
│
├── scripts/
│   ├── backup.sh
│   ├── changes.sh
│   ├── restore.sh
│   └── run_scheduled_backup.py
│
├── requirements.txt
└── README.md
```

## 5. Requirements

Before running the project, make sure the following are installed:

- Linux operating system
- Python 3
- pip
- rsync
- cron

On Debian-based Linux distributions, install the required system packages using:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip rsync cron
```

## 6. Installation and Setup

**Step 1: Clone the repository**

```bash
git clone https://github.com/ishugarg-codes/smart-incremental-backup-restore.git
```

**Step 2: Navigate to the project directory**

```bash
cd smart-incremental-backup-restore
```

**Step 3: Create a virtual environment**

```bash
python3 -m venv .venv
```

**Step 4: Activate the virtual environment**

```bash
source .venv/bin/activate
```

**Step 5: Install Python dependencies**

```bash
pip install -r requirements.txt
```

**Step 6: Make shell scripts executable**

```bash
chmod +x scripts/backup.sh
chmod +x scripts/changes.sh
chmod +x scripts/restore.sh
```

## 7. Running the Application

Start the Flask application:

```bash
python backend/app.py
```

Open the following address in your browser:

```text
http://127.0.0.1:5000
```

The dashboard provides access to backup creation, scheduling, backup history, file changes, and restore operations.

## 8. Metadata Management

The application uses JSON files to maintain backup and scheduling information.

- `metadata/backups.json` stores backup records, timestamps, backup types, file information, and status.
- `metadata/schedules.json` stores configured backup schedules.

## 9. Team Contributions

The project was developed by a three-member team:

- **Krish — Linux and Shell Programming:** Backup and restore scripts, incremental backup logic, and scheduling.
- **Garima — Backend Development:** Flask application, APIs, and JSON metadata management.
- **Ishu — Frontend Development:** Dashboard interface, HTML, CSS, JavaScript, and frontend-backend integration.

## 10. Project Objective

The main objective is to demonstrate how Linux shell scripting and open-source tools can be used to build a practical backup management system with incremental storage, version tracking, automated scheduling, and data restoration.

---

**Academic Project:** B.Tech Computer Science and Engineering  
**Project Domain:** Linux System Administration and Cybersecurity