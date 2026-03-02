from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QLineEdit, QComboBox, QScrollArea, QGridLayout
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from db import create_connection

# ---------------- Add/Edit School Form -----------------
class AddEditSchoolForm(QWidget):
    def __init__(self, session_id, school_id=None, refresh_callback=None):
        super().__init__()
        self.session_id = session_id  # integer ID for current session
        self.school_id = school_id
        self.refresh_callback = refresh_callback
        self.setWindowTitle("Add/Edit School")
        self.setGeometry(100, 50, 950, 600)
        self.init_ui()
        self.load_dropdown_values()
        if self.school_id:
            self.load_school_data()

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self.layout = QGridLayout(container)

        # Column 1
        self.country_cb = QComboBox(); self.country_cb.setEditable(True)
        self.district_cb = QComboBox(); self.district_cb.setEditable(True)
        self.school_name = QLineEdit()
        self.address1 = QLineEdit()
        self.address3 = QLineEdit()
        self.alt_mobile = QLineEdit()
        self.practical2 = QLineEdit()
        self.forms_submitted_on = QLineEdit()
        self.practical_no_submitted_on = QLineEdit()
        self.answer_paper_received_on = QLineEdit()
        self.certificate_marksheet_delivered_on = QLineEdit()
        self.certificate_completed_on = QLineEdit()
        self.certificate_written_by = QLineEdit()

        col1_widgets = [
            ("Country", self.country_cb),
            ("District", self.district_cb),
            ("School Name", self.school_name),
            ("Address Line1", self.address1),
            ("Address Line3", self.address3),
            ("Alternate Mobile Number", self.alt_mobile),
            ("Practical Examiner2", self.practical2),
            ("Forms Submitted On", self.forms_submitted_on),
            ("Practical Number Submitted On", self.practical_no_submitted_on),
            ("Answer Paper Received On", self.answer_paper_received_on),
            ("Certificate Marksheet Delivered On", self.certificate_marksheet_delivered_on),
            ("Certificate Completed On", self.certificate_completed_on),
            ("Certificate Written By", self.certificate_written_by)
        ]

        # Column 2
        self.state_cb = QComboBox(); self.state_cb.setEditable(True)
        self.center_no = QLineEdit()
        self.principal_name = QLineEdit()
        self.address2 = QLineEdit()
        self.mobile_number = QLineEdit()
        self.practical1 = QLineEdit()
        self.practical3 = QLineEdit()
        self.p_exam_complete_on = QLineEdit()
        self.theory_paper_delivered_on = QLineEdit()
        self.result_delivered_on = QLineEdit()
        self.marksheet_completed_on = QLineEdit()
        self.marksheet_written_by = QLineEdit()

        col2_widgets = [
            ("State", self.state_cb),
            ("Center No", self.center_no),
            ("Principal Name", self.principal_name),
            ("Address Line2", self.address2),
            ("Mobile Number", self.mobile_number),
            ("Practical Examiner1", self.practical1),
            ("Practical Examiner3", self.practical3),
            ("P Exam Complete On", self.p_exam_complete_on),
            ("Theory Paper Delivered On", self.theory_paper_delivered_on),
            ("Result Delivered On", self.result_delivered_on),
            ("Marksheet Completed On", self.marksheet_completed_on),
            ("Marksheet Written By", self.marksheet_written_by)
        ]

        max_rows = max(len(col1_widgets), len(col2_widgets))
        for i in range(max_rows):
            if i < len(col1_widgets):
                label, widget = col1_widgets[i]
                self.layout.addWidget(QLabel(label), i, 0)
                self.layout.addWidget(widget, i, 1)
            if i < len(col2_widgets):
                label, widget = col2_widgets[i]
                self.layout.addWidget(QLabel(label), i, 2)
                self.layout.addWidget(widget, i, 3)

        save_btn = QPushButton("Save School")
        save_btn.clicked.connect(self.save_school)
        self.layout.addWidget(save_btn, max_rows, 0, 1, 4)

        scroll.setWidget(container)
        main_layout = QVBoxLayout()
        main_layout.addWidget(scroll)
        self.setLayout(main_layout)

    def load_dropdown_values(self):
        """Load dropdowns (country/state/district) filtered by current session"""
        conn = create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT country FROM schools WHERE session_id=?", (self.session_id,))
        self.country_cb.clear(); self.country_cb.addItems([row[0] for row in cursor.fetchall() if row[0]])
        cursor.execute("SELECT DISTINCT state FROM schools WHERE session_id=?", (self.session_id,))
        self.state_cb.clear(); self.state_cb.addItems([row[0] for row in cursor.fetchall() if row[0]])
        cursor.execute("SELECT DISTINCT district FROM schools WHERE session_id=?", (self.session_id,))
        self.district_cb.clear(); self.district_cb.addItems([row[0] for row in cursor.fetchall() if row[0]])
        conn.close()

    def load_school_data(self):
        """Load data for editing a specific school"""
        conn = create_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT country, state, district, school_name,
                   address_line1, address_line2, address_line3,
                   mobile_number, alt_mobile_number, principal_name, center_no,
                   practical_examiner1, practical_examiner2, practical_examiner3,
                   forms_submitted_on, p_exam_complete_on, practical_no_submitted_on,
                   theory_paper_delivered_on, answer_paper_received_on,
                   result_delivered_on, certificate_marksheet_delivered_on, marksheet_completed_on,
                   certificate_completed_on, marksheet_written_by, certificate_written_by
            FROM schools
            WHERE id=? AND session_id=?
        """, (self.school_id, self.session_id))
        row = cursor.fetchone(); conn.close()
        if not row: return

        (country, state, district, school_name, address1, address2, address3,
         mobile_number, alt_mobile, principal_name, center_no, practical1, practical2, practical3,
         forms_submitted_on, p_exam_complete_on, practical_no_submitted_on, theory_paper_delivered_on,
         answer_paper_received_on, result_delivered_on, certificate_marksheet_delivered_on,
         marksheet_completed_on, certificate_completed_on, marksheet_written_by, certificate_written_by) = row

        self.country_cb.setCurrentText(country or "")
        if state and self.state_cb.findText(state) == -1: self.state_cb.addItem(state)
        self.state_cb.setCurrentText(state or "")
        self.district_cb.setCurrentText(district or "")
        self.school_name.setText(school_name or "")
        self.address1.setText(address1 or "")
        self.address2.setText(address2 or "")
        self.address3.setText(address3 or "")
        self.mobile_number.setText(mobile_number or "")
        self.alt_mobile.setText(alt_mobile or "")
        self.principal_name.setText(principal_name or "")
        self.center_no.setText(center_no or "")
        self.practical1.setText(practical1 or "")
        self.practical2.setText(practical2 or "")
        self.practical3.setText(practical3 or "")
        self.forms_submitted_on.setText(forms_submitted_on or "")
        self.p_exam_complete_on.setText(p_exam_complete_on or "")
        self.practical_no_submitted_on.setText(practical_no_submitted_on or "")
        self.theory_paper_delivered_on.setText(theory_paper_delivered_on or "")
        self.answer_paper_received_on.setText(answer_paper_received_on or "")
        self.result_delivered_on.setText(result_delivered_on or "")
        self.certificate_marksheet_delivered_on.setText(certificate_marksheet_delivered_on or "")
        self.marksheet_completed_on.setText(marksheet_completed_on or "")
        self.certificate_completed_on.setText(certificate_completed_on or "")
        self.marksheet_written_by.setText(marksheet_written_by or "")
        self.certificate_written_by.setText(certificate_written_by or "")

    def save_school(self):
        """Save or update school tied to the current session"""
        data = (
            self.country_cb.currentText().strip(),
            self.state_cb.currentText().strip(),
            self.district_cb.currentText().strip(),
            self.school_name.text().strip(),
            self.address1.text().strip(),
            self.address2.text().strip(),
            self.address3.text().strip(),
            self.mobile_number.text().strip(),
            self.alt_mobile.text().strip(),
            self.principal_name.text().strip(),
            self.center_no.text().strip(),
            self.practical1.text().strip(),
            self.practical2.text().strip(),
            self.practical3.text().strip(),
            self.forms_submitted_on.text().strip(),
            self.p_exam_complete_on.text().strip(),
            self.practical_no_submitted_on.text().strip(),
            self.theory_paper_delivered_on.text().strip(),
            self.answer_paper_received_on.text().strip(),
            self.result_delivered_on.text().strip(),
            self.certificate_marksheet_delivered_on.text().strip(),
            self.marksheet_completed_on.text().strip(),
            self.certificate_completed_on.text().strip(),
            self.marksheet_written_by.text().strip(),
            self.certificate_written_by.text().strip()
        )
        conn = create_connection(); cursor = conn.cursor()
        try:
            if self.school_id:
                cursor.execute("""
                    UPDATE schools SET
                        country=?, state=?, district=?, school_name=?, address_line1=?, address_line2=?, address_line3=?,
                        mobile_number=?, alt_mobile_number=?, principal_name=?, center_no=?,
                        practical_examiner1=?, practical_examiner2=?, practical_examiner3=?,
                        forms_submitted_on=?, p_exam_complete_on=?, practical_no_submitted_on=?,
                        theory_paper_delivered_on=?, answer_paper_received_on=?,
                        result_delivered_on=?, certificate_marksheet_delivered_on=?, marksheet_completed_on=?,
                        certificate_completed_on=?, marksheet_written_by=?, certificate_written_by=?
                    WHERE id=? AND session_id=?
                """, (*data, self.school_id, self.session_id))
            else:
                cursor.execute("""
                    INSERT INTO schools(
                        session_id, country, state, district, school_name,
                        address_line1, address_line2, address_line3,
                        mobile_number, alt_mobile_number, principal_name, center_no,
                        practical_examiner1, practical_examiner2, practical_examiner3,
                        forms_submitted_on, p_exam_complete_on, practical_no_submitted_on,
                        theory_paper_delivered_on, answer_paper_received_on,
                        result_delivered_on, certificate_marksheet_delivered_on, marksheet_completed_on,
                        certificate_completed_on, marksheet_written_by, certificate_written_by
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (self.session_id, *data))
            conn.commit()
            QMessageBox.information(self, "Success", "School saved successfully.")
            if self.refresh_callback: self.refresh_callback()
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not save school.\n{str(e)}")
        finally:
            conn.close()


# ---------------- Main School Entry UI -----------------
class SchoolEntryWindow(QWidget):
    def __init__(self, session_id):
        super().__init__()
        self.session_id = session_id
        self.setWindowTitle("School Entry / Add School")
        self.setGeometry(100, 50, 1200, 600)
        self.init_ui()
        self.load_schools()

    def init_ui(self):
        main_layout = QVBoxLayout()
        title_label = QLabel("Schools List")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        self.table = QTableWidget()
        self.table.setColumnCount(11)
        self.table.setHorizontalHeaderLabels([
            "ID", "School Name", "Country", "State", "District",
            "Mobile No", "Alternate Mobile No", "Center No",
            "Principal Name", "Address Line1", "Address Line2"
        ])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.hideColumn(0)  # hide ID
        main_layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        for text, func in [("Add School", self.add_school),
                           ("Edit School", self.edit_school),
                           ("Delete School", self.delete_school),
                           ("Refresh", self.load_schools)]:
            btn = QPushButton(text)
            btn.clicked.connect(func)
            btn_layout.addWidget(btn)
        main_layout.addLayout(btn_layout)
        self.setLayout(main_layout)

    def load_schools(self):
        conn = create_connection(); cursor = conn.cursor()
        cursor.execute("""
            SELECT id, school_name, country, state, district,
                   mobile_number, alt_mobile_number, center_no,
                   principal_name, address_line1, address_line2
            FROM schools
            WHERE session_id=?
            ORDER BY school_name
        """, (self.session_id,))
        rows = cursor.fetchall(); conn.close()
        self.table.setRowCount(0)
        for row_data in rows:
            row_idx = self.table.rowCount()
            self.table.insertRow(row_idx)
            for col_idx, item in enumerate(row_data):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(item) if item else ""))

    def add_school(self):
        self.form = AddEditSchoolForm(self.session_id, refresh_callback=self.load_schools)
        self.form.show()

    def edit_school(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Selection Error", "Please select a school to edit.")
            return
        school_id_item = self.table.item(selected, 0)
        if not school_id_item or not school_id_item.text().isdigit():
            QMessageBox.critical(self, "Error", "Invalid school ID. Please refresh the list.")
            return
        self.form = AddEditSchoolForm(self.session_id, school_id=int(school_id_item.text()), refresh_callback=self.load_schools)
        self.form.show()

    def delete_school(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Selection Error", "Please select a school to delete.")
            return
        school_id_item = self.table.item(selected, 0)
        if not school_id_item or not school_id_item.text().isdigit():
            QMessageBox.critical(self, "Error", "Invalid school ID. Please refresh the list.")
            return
        school_id = int(school_id_item.text())
        confirm = QMessageBox.question(self, "Confirm Delete", "Are you sure you want to delete this school?")
        if confirm != QMessageBox.Yes:
            return
        conn = create_connection(); cursor = conn.cursor()
        cursor.execute("DELETE FROM schools WHERE id=? AND session_id=?", (school_id, self.session_id))
        conn.commit(); conn.close()
        QMessageBox.information(self, "Deleted", "School deleted successfully.")
        self.load_schools()
