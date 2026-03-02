from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QListWidget, QPushButton, QMessageBox
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt  # ✅ Needed for alignment
from db import create_connection

class OpenSessionWindow(QWidget):
    def __init__(self, main_window=None):
        """
        main_window: reference to MainWindow to update active session label
        """
        super().__init__()
        self.setWindowTitle("Open Existing Session")
        self.setFixedSize(350, 300)  # ✅ Small fixed-size window
        self.main_window = main_window
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Title
        title_label = QLabel("Select Existing Session")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)  # Center the title
        layout.addWidget(title_label)

        # List widget to display sessions
        self.session_list = QListWidget()
        layout.addWidget(self.session_list)

        # Load sessions from DB
        self.load_sessions()

        # Select button
        select_btn = QPushButton("Activate Session")
        select_btn.clicked.connect(self.activate_session)
        layout.addWidget(select_btn)

        self.setLayout(layout)

    def load_sessions(self):
        self.session_list.clear()
        conn = create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sessions ORDER BY created_on DESC")
        sessions = cursor.fetchall()
        conn.close()

        if sessions:
            for s in sessions:
                self.session_list.addItem(s[0])
        else:
            QMessageBox.information(self, "No Sessions", "No sessions found. Please create a new session first.")

    def activate_session(self):
        selected_items = self.session_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Selection Error", "Please select a session to activate.")
            return

        session_name = selected_items[0].text()
        # Fetch session ID from DB
        conn = create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM sessions WHERE name=?", (session_name,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            QMessageBox.critical(self, "Error", "Selected session not found in DB.")
            return
        session_id = row[0]

        # Update main window
        if self.main_window:
            self.main_window.active_session_id = session_id
            self.main_window.active_session_name = session_name
            self.main_window.session_label.setText(f"Active Session: {session_name}")

        QMessageBox.information(self, "Session Activated", f"Session '{session_name}' is now active.")
        self.close()
