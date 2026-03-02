import os
import shutil

from PyQt5.QtWidgets import (
    QWidget, QLabel, QComboBox, QPushButton,
    QVBoxLayout, QHBoxLayout, QMessageBox
)

from db import create_connection
from openpyxl import load_workbook
from openpyxl.styles import Border, Side, Font


class GenerateMarksheetWindow(QWidget):

    # ---------------- INIT ----------------
    def __init__(self, active_session):
        super().__init__()

        self.setWindowTitle("Generate Marksheet")
        self.setFixedSize(450, 280)

        self.active_session = active_session
        self.conn = create_connection()

        self.session_id = None
        self.schools = []

        self.resolve_session()
        self.create_ui()
        self.load_schools()

    # ---------------- SESSION ----------------
    def resolve_session(self):
        cur = self.conn.cursor()

        if isinstance(self.active_session, int):
            self.session_id = self.active_session
            return

        cur.execute("SELECT id FROM sessions WHERE name=?", (self.active_session,))
        r = cur.fetchone()

        if r:
            self.session_id = r[0]
        else:
            QMessageBox.critical(self, "Session Error",
                                 f"Session '{self.active_session}' not found.")
            self.close()

    # ---------------- UI ----------------
    def create_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Select School:"))
        self.school_dropdown = QComboBox()
        layout.addWidget(self.school_dropdown)

        layout.addWidget(QLabel("Select Sheet Type:"))
        self.sheet_type_dropdown = QComboBox()
        self.sheet_type_dropdown.addItems(["Blank Marksheet", "Master Marksheet"])
        layout.addWidget(self.sheet_type_dropdown)

        button_frame = QWidget()
        button_layout = QHBoxLayout(button_frame)

        generate_button = QPushButton("Generate")
        generate_button.clicked.connect(self.generate_marksheet)
        button_layout.addWidget(generate_button)

        back_button = QPushButton("Back")
        back_button.clicked.connect(self.close)
        button_layout.addWidget(back_button)

        layout.addWidget(button_frame)

    # ---------------- LOAD SCHOOLS ----------------
    def load_schools(self):
        cur = self.conn.cursor()

        cur.execute("""
            SELECT id, school_name
            FROM schools
            WHERE session_id=?
            ORDER BY school_name
        """, (self.session_id,))

        self.schools = cur.fetchall()
        self.school_dropdown.clear()

        if not self.schools:
            QMessageBox.warning(self, "No Schools",
                                "No schools found for this session.")
            return

        for sid, name in self.schools:
            self.school_dropdown.addItem(name, sid)

    # ---------------- UTILITIES ----------------
    def clean_text(self, value):
        if value is None:
            return ""
        return str(value)[:35]

    def sanitize_filename(self, name):
        invalid = r'\/:*?"<>|'
        return "".join(c for c in name if c not in invalid)

    # ---------------- ROW STYLE ----------------
    def apply_row_style(self, ws, row, max_col):
        """Apply font size 13 and row height 30"""
        font_style = Font(size=13)

        # set row height
        ws.row_dimensions[row].height = 30

        # apply font to each column
        for col in range(1, max_col + 1):
            ws.cell(row=row, column=col).font = font_style

    # ---------------- BORDER DRAWER ----------------
    def apply_table_border(self, ws, start_row, end_row, max_col):

        thin = Side(style="thin")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        for row in range(start_row, end_row + 1):
            for col in range(1, max_col + 1):
                ws.cell(row=row, column=col).border = border

    # =========================================================
    # CONTROLLER
    # =========================================================
    def generate_marksheet(self):

        idx = self.school_dropdown.currentIndex()
        if idx < 0:
            QMessageBox.critical(self, "Error", "No school selected")
            return

        school_id = self.school_dropdown.itemData(idx)
        school_name = self.school_dropdown.currentText()
        sheet_type = self.sheet_type_dropdown.currentText()

        # -------- TEMPLATE --------
        if sheet_type == "Blank Marksheet":
            template_file = "blank_marksheet.xlsm"
        else:
            template_file = "master_marksheet.xlsx"

        template_path = os.path.join(os.getcwd(), template_file)

        if not os.path.exists(template_path):
            QMessageBox.critical(self, "Template Missing",
                                 f"{template_file} not found in program folder.")
            return

        # -------- OUTPUT --------
        output_dir = os.path.join(os.getcwd(), "generated_marksheet")
        os.makedirs(output_dir, exist_ok=True)

        safe_school = self.sanitize_filename(school_name)

        if sheet_type == "Blank Marksheet":
            filename = f"Blank_Marksheet_{safe_school}.xlsm"
        else:
            filename = f"Master_Marksheet_{safe_school}.xlsx"

        file_path = os.path.join(output_dir, filename)
        shutil.copyfile(template_path, file_path)

        # ---- Open workbook ----
        if sheet_type == "Blank Marksheet":
            wb = load_workbook(file_path, keep_vba=True)
        else:
            wb = load_workbook(file_path)

        ws = wb.active

        if sheet_type == "Blank Marksheet":
            self.generate_blank_marksheet(ws, school_id, school_name)
        else:
            self.generate_master_marksheet(ws, school_id, school_name)

        wb.save(file_path)

        QMessageBox.information(
            self,
            "Success",
            f"{sheet_type} generated successfully:\n{file_path}"
        )

    # =========================================================
    # BLANK MARKSHEET
    # =========================================================
    def generate_blank_marksheet(self, ws, school_id, school_name):

        cur = self.conn.cursor()

        cur.execute("SELECT name FROM sessions WHERE id=?", (self.session_id,))
        session_name = cur.fetchone()[0]
        ws["A4"] = f"PRACTICAL EXAMINATION FOR THE SESSION : {session_name}"

        cur.execute("""
            SELECT center_no, address_line1, address_line2, address_line3
            FROM schools
            WHERE id=? AND session_id=?
        """, (school_id, self.session_id))

        center_no, addr1, addr2, addr3 = cur.fetchone()

        ws["B6"] = self.clean_text(center_no)
        ws["F6"] = school_name
        ws["B7"] = " ".join(x for x in [addr1, addr2, addr3] if x)

        cur.execute("""
            SELECT roll_no, student_name, father_name, educational_year, subject_brief
            FROM students
            WHERE school_id=? AND session_id=?
            ORDER BY id
        """, (school_id, self.session_id))

        students = cur.fetchall()

        start_row = 11
        row = start_row

        for roll, name, father, year, subject in students:
            ws[f"A{row}"] = self.clean_text(roll)
            ws[f"B{row}"] = self.clean_text(name)
            ws[f"C{row}"] = self.clean_text(father)
            ws[f"D{row}"] = self.clean_text(year)
            ws[f"E{row}"] = self.clean_text(subject)

            self.apply_row_style(ws, row, 9)
            row += 1

        end_row = row - 1
        if end_row >= start_row:
            self.apply_table_border(ws, start_row, end_row, 9)

    # =========================================================
    # MASTER MARKSHEET
    # =========================================================
    def generate_master_marksheet(self, ws, school_id, school_name):

        cur = self.conn.cursor()

        cur.execute("SELECT name FROM sessions WHERE id=?", (self.session_id,))
        session_name = cur.fetchone()[0]
        ws["A4"] = f"RESULT OF THE ANNUAL EXAMINATION FOR THE SESSION : {session_name}"

        cur.execute("""
            SELECT center_no, address_line1, address_line2, address_line3
            FROM schools
            WHERE id=? AND session_id=?
        """, (school_id, self.session_id))

        center_no, addr1, addr2, addr3 = cur.fetchone()

        ws["B5"] = self.clean_text(center_no)
        ws["F5"] = school_name
        ws["B6"] = " ".join(x for x in [addr1, addr2, addr3] if x)

        cur.execute("""
            SELECT id, roll_no, student_name, father_name,
                   educational_year, subject_brief
            FROM students
            WHERE school_id=? AND session_id=?
            ORDER BY id
        """, (school_id, self.session_id))

        students = cur.fetchall()

        start_row = 10
        row = start_row

        for student in students:

            student_id, roll, name, father, year, subject = student

            cur.execute("""
                SELECT theory1, theory2, practical, division, remarks
                FROM marks
                WHERE student_id=? AND session_id=?
                ORDER BY id
            """, (student_id, self.session_id))

            marks_rows = cur.fetchall()

            theory1 = theory2 = practical = division = remarks = ""
            if marks_rows:
                theory1, theory2, practical, division, remarks = marks_rows[-1]

            ws.cell(row=row, column=1).value = self.clean_text(roll)
            ws.cell(row=row, column=2).value = self.clean_text(name)
            ws.cell(row=row, column=3).value = self.clean_text(father)
            ws.cell(row=row, column=4).value = self.clean_text(year)
            ws.cell(row=row, column=5).value = self.clean_text(subject)
            ws.cell(row=row, column=6).value = self.clean_text(theory1)
            ws.cell(row=row, column=7).value = self.clean_text(theory2)
            ws.cell(row=row, column=8).value = self.clean_text(practical)
            ws.cell(row=row, column=9).value = self.clean_text(division)
            ws.cell(row=row, column=10).value = self.clean_text(remarks)

            self.apply_row_style(ws, row, 10)
            row += 1

        end_row = row - 1
        if end_row >= start_row:
            self.apply_table_border(ws, start_row, end_row, 10)
