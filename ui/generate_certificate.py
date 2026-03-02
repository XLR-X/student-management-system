import os
import json
import time
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QMessageBox, QComboBox, QProgressDialog
)
from PyQt5.QtCore import Qt
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from db import create_connection

# ---------------- Directories ----------------
TEMPLATE_DIR = "templates"
OUTPUT_DIR = "output"
FONTS_DIR = "fonts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------- Register Fonts ----------------
if os.path.exists(FONTS_DIR):
    for f in os.listdir(FONTS_DIR):
        if f.lower().endswith(".ttf"):
            font_name = os.path.splitext(f)[0]
            pdfmetrics.registerFont(TTFont(font_name, os.path.join(FONTS_DIR, f)))

PDF_DPI = 300
DESIGNER_DPI = 72


# ---------------- Variable Mapping ----------------
FIELD_MAP = {
    # --- Students ---
    "Roll No": "s.roll_no",
    "Student Name": "s.student_name",
    "Father Name": "s.father_name",
    "Gender": "s.gender",
    "Date of Birth": "s.dob",
    "Educational Year": "s.educational_year",
    "Degree": "s.degree",
    "Subject": "s.subject",
    "Subject Brief": "s.subject_brief",

    # --- Marks ---
    "Theory 1": "m.theory1",
    "Theory 2": "m.theory2",
    "Practical": "m.practical",
    "Total": "m.total",
    "Division": "m.division",
    "Remarks": "m.remarks",

    # --- Schools ---
    "School ID": "sch.id",
    "Session ID": "s.session_id",
    "Country": "sch.country",
    "State": "sch.state",
    "District": "sch.district",
    "Center No": "sch.center_no",
    "School Name": "sch.school_name",
    "Principal Name": "sch.principal_name",
    "Address Line 1": "sch.address_line1",
    "Address Line 2": "sch.address_line2",
    "Address Line 3": "sch.address_line3",
    "Mobile Number": "sch.mobile_number",
    "Alternate Mobile Number": "sch.alt_mobile_number",
    "Practical Examiner 1": "sch.practical_examiner1",
    "Practical Examiner 2": "sch.practical_examiner2",
    "Practical Examiner 3": "sch.practical_examiner3",
    "Forms Submitted On": "sch.forms_submitted_on",
    "Practical Exam Complete On": "sch.p_exam_complete_on",
    "Practical No Submitted On": "sch.practical_no_submitted_on",
    "Theory Paper Delivered On": "sch.theory_paper_delivered_on",
    "Answer Paper Received On": "sch.answer_paper_received_on",
    "Result Delivered On": "sch.result_delivered_on",
    "Certificate Marksheet Delivered On": "sch.certificate_marksheet_delivered_on",
    "Marksheet Completed On": "sch.marksheet_completed_on",
    "Certificate Completed On": "sch.certificate_completed_on",
    "Marksheet Written By": "sch.marksheet_written_by",
    "Certificate Written By": "sch.certificate_written_by",

    # --- Sessions ---
    "Session Name": "sess.name",
    "Session Created On": "sess.created_on",

    # --- Extra placeholders ---
    "Year": "s.educational_year",
    "Date": "CURRENT_DATE",
    "Custom": "''"
}


class CertificateGenerator(QWidget):
    def __init__(self, active_session_id):
        super().__init__()
        self.active_session_id = active_session_id
        self.setWindowTitle("Certificate / Marksheet Generator")
        self.setGeometry(200, 100, 400, 300)
        self.create_ui()

    # ---------------- UI ----------------
    def create_ui(self):
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Select Template:"))
        self.template_combo = QComboBox()
        templates = [f.replace(".json", "") for f in os.listdir(TEMPLATE_DIR) if f.endswith(".json")]
        self.template_combo.addItems(templates)
        layout.addWidget(self.template_combo)

        layout.addWidget(QLabel("Select School:"))
        self.school_combo = QComboBox()
        self.load_schools()
        layout.addWidget(self.school_combo)

        layout.addWidget(QLabel("Select Student:"))
        self.student_combo = QComboBox()
        layout.addWidget(self.student_combo)

        self.school_combo.currentIndexChanged.connect(self.load_students)
        self.load_students()

        btn_generate = QPushButton("Generate PDFs")
        btn_generate.clicked.connect(self.generate_pdfs)
        layout.addWidget(btn_generate)

        self.setLayout(layout)

    # ---------------- Load Schools ----------------
    def load_schools(self):
        conn = create_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT school_name FROM schools
            WHERE session_id = ?
            ORDER BY school_name
        """, (self.active_session_id,))
        schools = [row[0] for row in cursor.fetchall()]
        conn.close()

        self.school_combo.clear()
        self.school_combo.addItems(schools)

    # ================= NEW load_students() =================
    def load_students(self):
        school_name = self.school_combo.currentText()
        if not school_name:
            self.student_combo.clear()
            return

        conn = create_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT s.id, s.roll_no, s.student_name
            FROM students s
            WHERE s.school_id = (
                SELECT id FROM schools WHERE school_name = ? AND session_id = ?
            )
            AND s.session_id = ?
            ORDER BY s.roll_no
        """, (school_name, self.active_session_id, self.active_session_id))

        students = cursor.fetchall()
        conn.close()

        self.student_combo.clear()

        # VERY IMPORTANT: store database id inside combobox
        self.student_combo.addItem("All Students", None)

        for sid, roll, name in students:
            display = f"{roll} - {name}"
            self.student_combo.addItem(display, sid)


    # ================= UPDATED generate_pdfs() =================
    def generate_pdfs(self):
        template_name = self.template_combo.currentText()
        school_name = self.school_combo.currentText()

        # Now we fetch ID instead of text
        selected_student_id = self.student_combo.currentData()

        if not template_name or not school_name:
            QMessageBox.warning(self, "Error", "Select a template and school first.")
            return

        template_path = os.path.join(TEMPLATE_DIR, f"{template_name}.json")
        with open(template_path, "r") as f:
            template = json.load(f)

        positions = template["positions"]
        scale_factor = PDF_DPI / DESIGNER_DPI
        x_offset = template.get("x_offset", 0) * scale_factor
        y_offset = template.get("y_offset", 0) * scale_factor

        conn = create_connection()
        cursor = conn.cursor()

        select_fields = ", ".join([f"{v} AS '{k}'" for k, v in FIELD_MAP.items()])

        base_query = f"""
            SELECT {select_fields}
            FROM students s
            LEFT JOIN marks m ON s.id = m.student_id AND s.session_id = m.session_id
            INNER JOIN schools sch ON s.school_id = sch.id
            INNER JOIN sessions sess ON s.session_id = sess.id
            WHERE s.school_id = (
                SELECT id FROM schools WHERE school_name = ? AND session_id = ?
            )
            AND s.session_id = ?
            AND m.id IS NOT NULL
        """

        params = [school_name, self.active_session_id, self.active_session_id]

        # exact student selection
        if selected_student_id is not None:
            base_query += " AND s.id = ?"
            params.append(selected_student_id)

        cursor.execute(base_query, tuple(params))
        rows = cursor.fetchall()
        col_names = [desc[0] for desc in cursor.description]
        conn.close()

        if not rows:
            QMessageBox.information(self, "No Data", "No marks found for selected student(s).")
            return

        progress = QProgressDialog("Generating Certificates...", "Cancel", 0, len(rows), self)
        progress.setWindowModality(Qt.WindowModal)
        progress.setWindowTitle("Processing")
        progress.setMinimumDuration(0)

        start_time = time.time()

        for index, row in enumerate(rows):
            if progress.wasCanceled():
                break

            record = dict(zip(col_names, row))
            record["Date"] = datetime.now().strftime("%d-%m-%Y")

            # ---- SUBJECT BASED UNIQUE FILE NAME (FIX #2) ----
            subject = str(record.get("Subject", "Unknown")).replace("/", "_")

            school_folder = os.path.join(OUTPUT_DIR, school_name)
            os.makedirs(school_folder, exist_ok=True)

            safe_name = str(record.get("Student Name","")).replace("/", "_")
            safe_roll = str(record.get("Roll No","")).replace("/", "_")

            pdf_path = os.path.join(
                school_folder,
                f"Certificate_{safe_name}_{safe_roll}_{subject}.pdf"
            )

            # ---- PDF GENERATION ----
            c = pdf_canvas.Canvas(
                pdf_path,
                pagesize=(template["page_width"] * PDF_DPI, template["page_height"] * PDF_DPI)
            )

            for field, pos in positions.items():
                value = str(record.get(field, ""))

                font = pos.get("font_family", "Helvetica")
                size = pos.get("font_size", 12) * scale_factor
                x = pos["x"] * scale_factor + x_offset
                y = template["page_height"] * PDF_DPI - pos["y"] * scale_factor + y_offset

                c.setFont(font, size)
                c.drawString(x, y, value)

            c.showPage()
            c.save()

            progress.setValue(index + 1)

            elapsed = time.time() - start_time
            if index > 0:
                eta = (elapsed / (index + 1)) * (len(rows) - (index + 1))
                progress.setLabelText(
                    f"Generating Certificates... ({index+1}/{len(rows)})\nETA: {int(eta)} sec"
                )

        progress.close()
        QMessageBox.information(self, "Success", f"Generated {index+1} PDF(s).")
