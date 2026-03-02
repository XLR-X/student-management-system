from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
    QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QAbstractItemView, QStyledItemDelegate, QLineEdit
)
from PyQt5.QtCore import Qt, QEvent, QTimer
from PyQt5.QtGui import QFont
from db import create_connection


# ---------- TURBO DELEGATE ----------
class TurboDelegate(QStyledItemDelegate):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.installEventFilter(self.parent_window)
        return editor


class AddMarksWindow(QWidget):
    def __init__(self, session_id):
        super().__init__()
        self.session_id = session_id
        self.students = []
        self.turbo_mode = False

        # sorting state
        self._sort_column = -1
        self._sort_order = Qt.AscendingOrder

        self.setWindowTitle("Add / Edit Marks")
        self.resize(1100, 600)

        self.conn = create_connection()
        self.init_ui()
        self.load_schools()

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout()

        # -------- School filter --------
        filter_layout = QHBoxLayout()

        self.school_cb = QComboBox()
        self.school_cb.setMinimumWidth(350)

        font = QFont()
        font.setPointSize(12)
        self.school_cb.setFont(font)
        self.school_cb.setMinimumHeight(36)

        self.school_ok_btn = QPushButton("OK")
        self.school_ok_btn.clicked.connect(self.load_students)

        # Turbo button
        self.turbo_btn = QPushButton("Turbo OFF")
        self.turbo_btn.setCheckable(True)
        self.turbo_btn.setStyleSheet("background:#444;color:white;padding:6px;")
        self.turbo_btn.toggled.connect(self.toggle_turbo)

        filter_layout.addWidget(QLabel("Select School:"))
        filter_layout.addWidget(self.school_cb)
        filter_layout.addWidget(self.school_ok_btn)
        filter_layout.addStretch()
        filter_layout.addWidget(self.turbo_btn)

        layout.addLayout(filter_layout)

        # -------- Table --------
        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "Student Name", "Subject", "Subject in Brief",
            "Theory1", "Theory2", "Practical",
            "Total", "Division", "Remarks", "_id"
        ])

        # hide internal student id
        self.table.setColumnHidden(9, True)

        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setEditTriggers(QAbstractItemView.AllEditTriggers)

        # turbo delegate
        self.table.setItemDelegate(TurboDelegate(self))

        # header click sort only (no live sort)
        self.table.horizontalHeader().sectionClicked.connect(self.handle_header_sort)

        layout.addWidget(self.table)

        # -------- Buttons --------
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save All Marks")
        self.refresh_btn = QPushButton("Refresh")
        self.save_btn.clicked.connect(self.save_marks)
        self.refresh_btn.clicked.connect(self.load_students)
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.refresh_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    # ---------------- HEADER SORT ----------------
    def handle_header_sort(self, column):

        # ignore id column
        if column == 9:
            return

        # do not sort while editing
        if self.table.state() == QAbstractItemView.EditingState:
            return

        # toggle order
        if self._sort_column == column:
            self._sort_order = (
                Qt.DescendingOrder
                if self._sort_order == Qt.AscendingOrder
                else Qt.AscendingOrder
            )
        else:
            self._sort_column = column
            self._sort_order = Qt.AscendingOrder

        # temporary sort view
        self.table.setSortingEnabled(True)
        self.table.sortItems(column, self._sort_order)
        self.table.setSortingEnabled(False)

    # ---------------- TURBO ----------------
    def toggle_turbo(self, checked):
        self.turbo_mode = checked
        if checked:
            self.turbo_btn.setText("Turbo ON")
            self.turbo_btn.setStyleSheet("background:#00a86b;color:white;padding:6px;")
        else:
            self.turbo_btn.setText("Turbo OFF")
            self.turbo_btn.setStyleSheet("background:#444;color:white;padding:6px;")

    def start_editing(self, row, col):
        item = self.table.item(row, col)
        if item:
            self.table.editItem(item)

    # -------- KEYBOARD NAVIGATION --------
    def eventFilter(self, source, event):

        if not self.turbo_mode:
            return super().eventFilter(source, event)

        if event.type() == QEvent.KeyPress and isinstance(source, QLineEdit):

            key = event.key()
            current = self.table.currentIndex()

            if not current.isValid():
                return False

            row = current.row()
            col = current.column()

            def next_editable(r, c, step):
                while True:
                    c += step
                    if c < 3:
                        r -= 1
                        c = 8
                    elif c > 8:
                        r += 1
                        c = 3

                    if r < 0:
                        r = 0
                        break
                    if r >= self.table.rowCount():
                        r = self.table.rowCount() - 1
                        break

                    return r, c
                return r, c

            if key == Qt.Key_Right:
                row, col = next_editable(row, col, 1)
                self.table.setCurrentCell(row, col)
                QTimer.singleShot(0, lambda r=row, c=col: self.start_editing(r, c))
                return True

            if key == Qt.Key_Left:
                row, col = next_editable(row, col, -1)
                self.table.setCurrentCell(row, col)
                QTimer.singleShot(0, lambda r=row, c=col: self.start_editing(r, c))
                return True

        return super().eventFilter(source, event)

    # ---------------- Load Schools ----------------
    def load_schools(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, school_name FROM schools WHERE session_id=? ORDER BY school_name",
            (self.session_id,)
        )

        self.school_cb.clear()
        for sid, name in cur.fetchall():
            self.school_cb.addItem(name, sid)

    # ---------------- Load Students ----------------
    def load_students(self):
        school_index = self.school_cb.currentIndex()
        if school_index < 0:
            QMessageBox.warning(self, "No School Selected", "Please select a school first.")
            return

        school_id = self.school_cb.itemData(school_index)

        # reset sorting state
        self._sort_column = -1
        self._sort_order = Qt.AscendingOrder
        self.table.setSortingEnabled(False)

        cur = self.conn.cursor()
        cur.execute("""
            SELECT s.id, s.student_name, s.subject, s.subject_brief,
                   m.theory1, m.theory2, m.practical, m.total, m.division, m.remarks
            FROM students s
            LEFT JOIN marks m
                ON s.id = m.student_id AND m.session_id = ?
            WHERE s.school_id = ?
            ORDER BY s.id ASC
        """, (self.session_id, school_id))

        self.table.setRowCount(0)

        for row_data in cur.fetchall():
            row = self.table.rowCount()
            self.table.insertRow(row)

            student_id, name, subject, subject_brief, th1, th2, prac, total, div, rem = row_data

            # non-editable fields
            name_item = QTableWidgetItem(name)
            name_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            self.table.setItem(row, 0, name_item)

            sub_item = QTableWidgetItem(subject or "")
            sub_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            self.table.setItem(row, 1, sub_item)

            brief_item = QTableWidgetItem(subject_brief or "")
            brief_item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            self.table.setItem(row, 2, brief_item)

            # editable marks
            self.table.setItem(row, 3, QTableWidgetItem("" if th1 is None else str(th1)))
            self.table.setItem(row, 4, QTableWidgetItem("" if th2 is None else str(th2)))
            self.table.setItem(row, 5, QTableWidgetItem("" if prac is None else str(prac)))
            self.table.setItem(row, 6, QTableWidgetItem("" if total is None else str(total)))
            self.table.setItem(row, 7, QTableWidgetItem(div or ""))
            self.table.setItem(row, 8, QTableWidgetItem(rem or ""))

            # CRITICAL: store real DB identity
            id_item = QTableWidgetItem(str(student_id))
            self.table.setItem(row, 9, id_item)

    # ---------------- Save Marks ----------------
    def save_marks(self):

        # block sorting while saving
        self.table.setSortingEnabled(False)

        cur = self.conn.cursor()

        cur.execute("SELECT student_id, id FROM marks WHERE session_id=?", (self.session_id,))
        existing_marks = {row[0]: row[1] for row in cur.fetchall()}

        for row in range(self.table.rowCount()):

            # REAL identity from hidden column
            student_id = int(self.table.item(row, 9).text())

            try:
                th1 = float(self.table.item(row, 3).text()) if self.table.item(row, 3).text() else None
                th2 = float(self.table.item(row, 4).text()) if self.table.item(row, 4).text() else None
                practical = float(self.table.item(row, 5).text()) if self.table.item(row, 5).text() else None
            except ValueError:
                QMessageBox.warning(self, "Input Error", f"Invalid marks at row {row + 1}.")
                return

            total = float(self.table.item(row, 6).text()) if self.table.item(row, 6).text() else None
            division = self.table.item(row, 7).text().strip()
            remarks = self.table.item(row, 8).text().strip()

            cur.execute("""
                INSERT OR REPLACE INTO marks(
                    id, session_id, student_id,
                    theory1, theory2, practical, total, division, remarks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                existing_marks.get(student_id),
                self.session_id,
                student_id,
                th1, th2, practical,
                total,
                division,
                remarks
            ))

        self.conn.commit()
        self.load_students()
        QMessageBox.information(self, "Saved", "Marks saved successfully.")
