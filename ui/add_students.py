from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QLabel, QAbstractItemView,
    QStyledItemDelegate, QLineEdit
)
from PyQt5.QtCore import Qt, QEvent, QTimer
from PyQt5.QtGui import QFont
from db import create_connection


# ---------------- TURBO DELEGATE ----------------
class TurboDelegate(QStyledItemDelegate):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.installEventFilter(self.parent_window)
        return editor


# ---------------- MAIN WINDOW ----------------
class AddStudentsWindow(QWidget):
    def __init__(self, session_id):
        super().__init__()
        self.session_id = session_id
        self.conn = create_connection()

        self.to_delete_ids = set()
        self._auto_adding = False
        self.turbo_mode = False

        self._sort_column = -1
        self._sort_order = Qt.AscendingOrder

        self.setWindowTitle("Add / Edit Students")
        self.resize(1200, 600)

        self.init_ui()
        self.load_schools()

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout()

        top = QHBoxLayout()

        self.school_cb = QComboBox()
        self.school_cb.setMinimumWidth(350)

        font = QFont()
        font.setPointSize(12)
        self.school_cb.setFont(font)
        self.school_cb.setMinimumHeight(36)

        ok = QPushButton("OK")
        ok.clicked.connect(self.load_students)

        self.turbo_btn = QPushButton("Turbo OFF")
        self.turbo_btn.setCheckable(True)
        self.turbo_btn.setStyleSheet("background:#444;color:white;padding:6px;")
        self.turbo_btn.toggled.connect(self.toggle_turbo)

        top.addWidget(QLabel("Select School:"))
        top.addWidget(self.school_cb)
        top.addWidget(ok)
        top.addStretch()
        top.addWidget(self.turbo_btn)

        layout.addLayout(top)

        # ---------- TABLE ----------
        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "Roll No", "Student Name", "Father/Husband",
            "Gender", "DOB",
            "Educational Year", "Degree",
            "Subject", "Subject Brief", "_id"
        ])
        self.table.setColumnHidden(9, True)

        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setEditTriggers(QAbstractItemView.AllEditTriggers)

        self.table.setItemDelegate(TurboDelegate(self))
        self.table.horizontalHeader().sectionClicked.connect(self.handle_header_sort)
        self.table.itemChanged.connect(self.on_item_changed)

        layout.addWidget(self.table)

        # ---------- BUTTONS ----------
        btns = QHBoxLayout()
        for text, fn in [
            ("Add Row", self.add_empty_row),
            ("Delete Row", self.delete_selected_row),
            ("Save All", self.save_all_students),
            ("Refresh", self.load_students)
        ]:
            b = QPushButton(text)
            b.clicked.connect(fn)
            btns.addWidget(b)

        layout.addLayout(btns)
        self.setLayout(layout)

    # ---------------- SORT ----------------
    def handle_header_sort(self, column):
        if column == 9:
            return

        if self.table.state() == QAbstractItemView.EditingState:
            return

        if self._sort_column == column:
            self._sort_order = Qt.DescendingOrder if self._sort_order == Qt.AscendingOrder else Qt.AscendingOrder
        else:
            self._sort_column = column
            self._sort_order = Qt.AscendingOrder

        self.table.setSortingEnabled(True)
        self.table.sortItems(column, self._sort_order)
        self.table.setSortingEnabled(False)

    # ---------------- TURBO ----------------
    def toggle_turbo(self, checked):
        self.turbo_mode = checked
        self.turbo_btn.setText("Turbo ON" if checked else "Turbo OFF")

    def start_editing(self, row, col):
        item = self.table.item(row, col)
        if not item:
            return

        # make the cell active
        self.table.setCurrentCell(row, col)

        # open editor
        self.table.editItem(item)

        # put cursor inside text
        editor = self.table.findChild(QLineEdit)
        if editor:
            editor.setFocus()
            editor.selectAll()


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

            # ---------- RIGHT ARROW ----------
            if key == Qt.Key_Right:

                # commit current edit
                self.table.closePersistentEditor(self.table.currentItem())

                col += 1
                if col >= self.table.columnCount() - 1:  # skip hidden id column
                    col = 0
                    row += 1

                if row >= self.table.rowCount():
                    row = self.table.rowCount() - 1

                self.table.setCurrentCell(row, col)

                # reopen editor properly
                QTimer.singleShot(0, lambda r=row, c=col: self.start_editing(r, c))
                return True

            # ---------- LEFT ARROW ----------
            if key == Qt.Key_Left:

                self.table.closePersistentEditor(self.table.currentItem())

                col -= 1
                if col < 0:
                    row -= 1
                    col = self.table.columnCount() - 2

                if row < 0:
                    row = 0

                self.table.setCurrentCell(row, col)
                QTimer.singleShot(0, lambda r=row, c=col: self.start_editing(r, c))
                return True

        return super().eventFilter(source, event)


    # ---------------- LOAD SCHOOLS ----------------
    def load_schools(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, school_name FROM schools WHERE session_id=? ORDER BY school_name",
            (self.session_id,)
        )
        self.school_cb.clear()
        for sid, name in cur.fetchall():
            self.school_cb.addItem(name, sid)

    # ---------------- LOAD STUDENTS ----------------
    def load_students(self):
        idx = self.school_cb.currentIndex()
        if idx < 0:
            return

        self.current_school_id = self.school_cb.itemData(idx)
        self.to_delete_ids.clear()

        cur = self.conn.cursor()
        cur.execute("""
            SELECT id, roll_no, student_name, father_name, gender, dob,
                   educational_year, degree, subject, subject_brief
            FROM students
            WHERE session_id=? AND school_id=?
            ORDER BY id ASC
        """, (self.session_id, self.current_school_id))

        self.table.blockSignals(True)
        self.table.setRowCount(0)

        for row in cur.fetchall():
            self.add_student_row(row)

        self.add_empty_row()
        self.table.blockSignals(False)

    # ---------------- ROW MANAGEMENT ----------------
    def add_student_row(self, data=None):
        r = self.table.rowCount()
        self.table.insertRow(r)

        def item(v):
            return QTableWidgetItem("" if v is None else str(v))

        if data:
            sid, roll, name, father, gender, dob, edu, deg, sub, brief = data
            values = [roll, name, father, gender, dob, edu, deg, sub, brief, sid]
        else:
            values = [""] * 9 + [None]

        for c, v in enumerate(values):
            self.table.setItem(r, c, item(v))

    def add_empty_row(self):
        self.add_student_row()

    # ---------------- AUTO ADD ----------------
    def on_item_changed(self, item):
        if self._auto_adding:
            return

        row = item.row()
        last_row = self.table.rowCount() - 1

        if row != last_row:
            return

        for col in range(self.table.columnCount() - 1):
            cell = self.table.item(row, col)
            if cell and cell.text().strip():
                self._auto_adding = True
                self.add_empty_row()
                self._auto_adding = False
                return

    # ---------------- DELETE ----------------
    def delete_selected_row(self):
        r = self.table.currentRow()
        if r < 0:
            return

        id_item = self.table.item(r, 9)
        if id_item and id_item.text():
            self.to_delete_ids.add(int(id_item.text()))

        self.table.removeRow(r)

    # ---------------- SAVE (ROLL BASED) ----------------
    def save_all_students(self):

        cur = self.conn.cursor()

        for r in range(self.table.rowCount()):

            roll = self._txt(r, 0).strip()

            # ---------------- IGNORE EMPTY AUTO ROW ----------------
            if not roll:
                continue

            sid = self._txt(r, 9)

            data = (
                self.session_id,
                self.current_school_id,
                roll,
                self._txt(r, 1),   # name (optional)
                self._txt(r, 2),
                self._txt(r, 3) or None,
                self._txt(r, 4) or None,
                self._txt(r, 5),
                self._txt(r, 6),
                self._txt(r, 7),
                self._txt(r, 8),
            )

            try:
                # ---------- UPDATE EXISTING STUDENT ----------
                if sid:
                    cur.execute("""
                        UPDATE students SET
                            session_id=?, school_id=?, roll_no=?, student_name=?,
                            father_name=?, gender=?, dob=?, educational_year=?,
                            degree=?, subject=?, subject_brief=?
                        WHERE id=?
                    """, (*data, sid))

                # ---------- INSERT NEW STUDENT ----------
                else:
                    cur.execute("""
                        INSERT INTO students
                        (session_id, school_id, roll_no, student_name, father_name,
                         gender, dob, educational_year, degree, subject, subject_brief)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """, data)

                    # write student_id back to hidden column
                    new_id = cur.lastrowid
                    self.table.item(r, 9).setText(str(new_id))

            except Exception:
                self.conn.rollback()
                QMessageBox.critical(
                    self,
                    "Duplicate Roll Number",
                    f"Row {r+1}: Roll number '{roll}' already exists in this school."
                )
                return

        # ---------------- HANDLE DELETIONS ----------------
        for sid in self.to_delete_ids:
            cur.execute("DELETE FROM marks WHERE student_id=?", (sid,))
            cur.execute("DELETE FROM students WHERE id=?", (sid,))

        self.conn.commit()
        QMessageBox.information(self, "Saved", "Students saved successfully")
        self.load_students()


    # ---------------- HELPER ----------------
    def _txt(self, r, c):
        item = self.table.item(r, c)
        return item.text().strip() if item else ""
