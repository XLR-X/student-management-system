# ui/create_session.py

import sys
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QLineEdit, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from db import create_connection

class CreateSessionWindow(QWidget):
    # ✅ Signal to notify MainWindow of the newly created session
    session_created = pyqtSignal(int, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Create New Session")
        self.setGeometry(300, 200, 400, 200)

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Label and input field
        label = QLabel("Enter New Session Name (e.g., 2025-26):")
        self.session_input = QLineEdit()
        self.session_input.setPlaceholderText("2025-26")

        # Create button
        create_button = QPushButton("Create Session")
        create_button.clicked.connect(self.create_session)

        layout.addWidget(label)
        layout.addWidget(self.session_input)
        layout.addWidget(create_button)

        self.setLayout(layout)

    def create_session(self):
        session_name = self.session_input.text().strip()

        if not session_name:
            QMessageBox.warning(self, "Input Error", "Session name cannot be empty.")
            return

        conn = None
        try:
            conn = create_connection()
            cursor = conn.cursor()

            cursor.execute("INSERT INTO sessions (name) VALUES (?)", (session_name,))
            conn.commit()

            new_session_id = cursor.lastrowid

            # ✅ Emit signal so MainWindow updates instantly
            self.session_created.emit(new_session_id, session_name)

            QMessageBox.information(self, "Success", f"Session '{session_name}' created successfully!")
            self.close()

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Could not create session:\n{e}")

        finally:
            if conn:
                conn.close()


if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = CreateSessionWindow()
    window.show()
    sys.exit(app.exec_())
