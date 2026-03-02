import sys
import os
import shutil
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QMessageBox, QInputDialog
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt

from db import create_connection, init_db, DB_FILE
from ui.create_session import CreateSessionWindow
from ui.open_session import OpenSessionWindow
from ui.school_entry import SchoolEntryWindow
from ui.add_students import AddStudentsWindow
from ui.add_marks import AddMarksWindow
from ui.generate_marksheet import GenerateMarksheetWindow
from ui.generate_certificate import CertificateGenerator
from ui.backup_recovery import BackupRestoreDialog

BACKUP_DIR = "backup"
os.makedirs(BACKUP_DIR, exist_ok=True)

# Initialize DB (creates tables if needed)
init_db()
def ensure_footer_logo():
    src = os.path.join(os.getcwd(), "footer.png")   # logo packaged with your app
    dst_dir = r"C:\temp"
    dst = os.path.join(dst_dir, "footer.png")

    os.makedirs(dst_dir, exist_ok=True)

    if os.path.exists(src):
        shutil.copyfile(src, dst)
ensure_footer_logo()
class MainWindow(QWidget):
    """
    Main application window.
    Shows organisation title, active session label and buttons to open other windows.
    Listens for session_created/session_opened signals from child windows (if they emit them)
    and updates the session label instantly without restarting the app.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Student Management System")
        self.setGeometry(200, 100, 800, 600)

        self.active_session_id = None
        self.active_session_name = None

        # will hold QLabel instance after UI init
        self.session_label = None

        # load last session or prompt to create one
        self.check_or_create_session()

        # build UI after session values are set
        self.init_ui()

    # -------------------- Session Handling --------------------
    def check_or_create_session(self):
        """
        Loads the most recently created session from DB.
        If none exists, prompts the user to create one immediately.
        """
        conn = None
        try:
            conn = create_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM sessions ORDER BY created_on DESC LIMIT 1")
            row = cursor.fetchone()

            if row:
                self.active_session_id = row[0]
                self.active_session_name = row[1]
            else:
                # Prompt user to create a new session
                while True:
                    session_name, ok = QInputDialog.getText(
                        self, "No Session Found",
                        "No active session found. Enter new session name (e.g., 2025-26):"
                    )
                    if not ok:
                        # user cancelled -> exit app
                        sys.exit()
                    session_name = session_name.strip()
                    if not session_name:
                        QMessageBox.warning(self, "Input Error", "Session name cannot be empty.")
                        continue
                    try:
                        cursor.execute("INSERT INTO sessions (name) VALUES (?)", (session_name,))
                        conn.commit()
                        self.active_session_id = cursor.lastrowid
                        self.active_session_name = session_name
                        QMessageBox.information(self, "Success",
                                                f"Session '{session_name}' created successfully.")
                        break
                    except Exception as e:
                        QMessageBox.critical(self, "Error", f"Could not create session.\n{str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to access database:\n{e}")
            sys.exit(1)
        finally:
            if conn:
                conn.close()

    # -------------------- UI Layout --------------------
    def init_ui(self):
        main_layout = QVBoxLayout()

        # Top section: logo, title and active session label
        top_layout = QVBoxLayout()

        # Logo (optional - won't crash if missing)
        logo_label = QLabel()
        if os.path.exists("logo.png"):
            try:
                pixmap = QPixmap("logo.png").scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                logo_label.setPixmap(pixmap)
            except Exception:
                pass
        logo_label.setAlignment(Qt.AlignCenter)
        top_layout.addWidget(logo_label)

        # Organisation Title
        title_label = QLabel("BHARATIYA SANGEET-O SANSKRITI SAMSAD")
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        top_layout.addWidget(title_label)

        # Active Session Label (dynamic)
        self.session_label = QLabel()
        self.session_label.setFont(QFont("Arial", 14))
        self.session_label.setAlignment(Qt.AlignCenter)
        self.update_session_label()  # set initial text
        top_layout.addWidget(self.session_label)

        main_layout.addLayout(top_layout)

        # Buttons
        button_layout = QVBoxLayout()
        button_layout.setSpacing(8)
        buttons = [
            ("Create New Session", self.open_create_session),
            ("Open Existing Session", self.open_existing_session),
            ("School Entry / Add School", self.open_school_entry),
            ("Examination Form Entry / Add Students", self.open_add_students),
            ("Marksheet Entry / Add Marks", self.open_add_marks),
            ("Generate - Blank/Master Marksheet", self.open_generate_marksheet),
            ("Certificate / Marksheet Generator", self.open_certificate_generator),
            ("Backup / Restore", self.open_backup_restore)
        ]

        for text, func in buttons:
            btn = QPushButton(text)
            btn.setFixedHeight(40)
            btn.clicked.connect(func)
            button_layout.addWidget(btn)

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    # -------------------- Session label update --------------------
    def update_session_label(self):
        """Update the session label text based on current active session variables."""
        if self.session_label is None:
            return
        if self.active_session_name:
            self.session_label.setText(f"Active Session: {self.active_session_name}")
        else:
            self.session_label.setText("Active Session: None")

    # -------------------- Window Functions --------------------
    def open_generate_marksheet(self):
        if not self.active_session_id:
            QMessageBox.warning(self, "No Active Session", "Please create or open a session first.")
            return
        self.gen_marks_window = GenerateMarksheetWindow(self.active_session_id)
        self.gen_marks_window.show()

    def open_certificate_generator(self):
        if not self.active_session_id:
            QMessageBox.warning(self, "No Active Session", "Please create or open a session first.")
            return
        self.cert_window = CertificateGenerator(self.active_session_id)
        self.cert_window.show()

    def open_create_session(self):
        self.cs_window = CreateSessionWindow()
        try:
            self.cs_window.session_created.connect(self.on_session_created)
        except Exception:
            try:
                self.cs_window.destroyed.connect(lambda: self.refresh_last_session())
            except Exception:
                pass
        self.cs_window.show()

    def open_existing_session(self):
        """
        Open OpenSessionWindow. Prefer signal 'session_opened' if available.
        """
        self.os_window = OpenSessionWindow(main_window=self)
        try:
            self.os_window.session_opened.connect(self.on_session_opened)
        except Exception:
            try:
                self.os_window.destroyed.connect(lambda: self.refresh_last_session())
            except Exception:
                pass
        self.os_window.show()

    def refresh_last_session(self):
        """
        Reloads the latest session from DB (most recently created) and updates UI.
        This is a safe fallback when child windows do not emit signals.
        """
        conn = None
        try:
            conn = create_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM sessions ORDER BY created_on DESC LIMIT 1")
            row = cursor.fetchone()
            if row:
                self.active_session_id = row[0]
                self.active_session_name = row[1]
            else:
                self.active_session_id = None
                self.active_session_name = None
            self.update_session_label()
        except Exception as e:
            print("Failed to refresh session:", e)
        finally:
            if conn:
                conn.close()

    def open_school_entry(self):
        if not self.active_session_id:
            QMessageBox.warning(self, "No Active Session", "Please create or open a session first.")
            return
        self.school_window = SchoolEntryWindow(self.active_session_id)
        self.school_window.show()

    def open_add_students(self):
        if not self.active_session_id:
            QMessageBox.warning(self, "No Active Session", "Please create or open a session first.")
            return
        self.add_students_window = AddStudentsWindow(self.active_session_id)
        self.add_students_window.show()

    def open_add_marks(self):
        if not self.active_session_id:
            QMessageBox.warning(self, "No Active Session", "Please create or open a session first.")
            return
        self.add_marks_window = AddMarksWindow(self.active_session_id)
        self.add_marks_window.show()

    # -------------------- Backup / Restore --------------------
    def open_backup_restore(self):
        backup_window = BackupRestoreDialog(self)
        backup_window.exec_()

    # -------------------- Session signal handlers --------------------
    def on_session_created(self, session_id, session_name):
        self.active_session_id = session_id
        self.active_session_name = session_name
        self.update_session_label()

    def on_session_opened(self, session_id, session_name):
        """
        Handler for OpenSessionWindow.session_opened(session_id, session_name)
        """
        try:
            self.active_session_id = session_id
            self.active_session_name = session_name
            self.update_session_label()
        except Exception as e:
            print("Error in on_session_opened:", e)

    # -------------------- Close event (backup) --------------------
    def closeEvent(self, event):
        reply = QMessageBox.question(
            self,
            "Exit Confirmation",
            "Are you sure you want to exit the application?",
            QMessageBox.Ok | QMessageBox.Cancel
        )

        if reply == QMessageBox.Cancel:
            event.ignore()
            return

        try:
            timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")
            backup_filename = f"database_backup_exit_saving_{timestamp}.db"
            backup_path = os.path.join(BACKUP_DIR, backup_filename)
            shutil.copy2(DB_FILE, backup_path)
            # Optional: avoid modal popups on shutdown if you prefer quiet backup
            QMessageBox.information(self, "Backup Created", f"Backup created before exiting:\\n{backup_path}")
        except Exception as e:
            QMessageBox.critical(self, "Backup Failed", f"Could not backup the database:\\n{e}")

        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec_())
