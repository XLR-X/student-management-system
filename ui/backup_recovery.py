import os
import shutil
import sqlite3
from datetime import datetime
from PyQt5.QtWidgets import (
    QDialog, QLabel, QPushButton, QVBoxLayout,
    QFileDialog, QMessageBox
)
from db import DB_FILE  # Path to your main SQLite database

# Backup folder
BACKUP_DIR = "backup"
os.makedirs(BACKUP_DIR, exist_ok=True)


class BackupRestoreDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Backup / Restore Database")
        self.setFixedSize(500, 250)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Backup / Restore your entire database"))

        # Backup button
        backup_btn = QPushButton("Backup Entire Database")
        backup_btn.clicked.connect(self.backup_database)
        layout.addWidget(backup_btn)

        # Restore button
        restore_btn = QPushButton("Restore Database from Backup")
        restore_btn.clicked.connect(self.restore_database)
        layout.addWidget(restore_btn)

        self.setLayout(layout)

    # --------------------------
    # Backup Function
    # --------------------------
    def backup_database(self):
        try:
            # Generate timestamped backup filename
            timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")
            backup_filename = f"database_backup_{timestamp}.db"
            backup_path = os.path.join(BACKUP_DIR, backup_filename)

            # Copy the database file
            shutil.copy2(DB_FILE, backup_path)
            QMessageBox.information(
                self,
                "Success",
                f"Database backed up successfully!\nSaved as:\n{backup_path}"
            )

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Backup failed: {e}")

    # --------------------------
    # Restore Function
    # --------------------------
    def restore_database(self):
        try:
            # Ask user to select a backup file
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select Backup Database File",
                BACKUP_DIR,
                "SQLite Database (*.db)"
            )
            if not file_path:
                return

            # Confirm overwrite
            confirm = QMessageBox.question(
                self,
                "Confirm Restore",
                "Restoring will overwrite your current database. Continue?",
                QMessageBox.Yes | QMessageBox.No
            )
            if confirm != QMessageBox.Yes:
                return

            # Replace the main database file
            shutil.copy2(file_path, DB_FILE)

            # Inform user and close app
            QMessageBox.information(
                self,
                "Restore Completed",
                "Database restored successfully!\nThe application will now close."
            )

            # Close the entire application
            import sys
            sys.exit(0)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Restore failed: {e}")
