"""Оценки — адаптивный с BottomNavBar для ученика"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.custom_icons import action_icon, status_icon
from components.navbar import BottomNavBar
from collections import defaultdict

class GradesScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/grades")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        if self.user.role == "student": self.build_student_view()
        elif self.user.role == "teacher": self.build_teacher_view()
        elif self.user.role == "parent": self.build_parent_view()
        else: self.build_student_view()

    def build_student_view(self):
        grades_list = ft.Column(spacing=8)
        try:
            marks_res = supabase.get_marks(student_id=self.user.user_id)
            marks_data = marks_res.data if hasattr(marks_res, 'data') else []
            subject_marks = defaultdict(list)
            for m in marks_data:
                subject_name = m.get("subjects", {}).get("name", "Неизвестно")
                subject_marks[subject_name].append(float(m.get("value", 0)))
            if not subject_marks: grades_list.controls.append(ft.Text("Пока нет оценок", color=ft.colors.ON_SURFACE_VARIANT))
            for subject, values in subject_marks.items():
                avg = sum(values) / len(values) if values else 0
                marks_text = "  ".join([f"{v:.0f}" for v in values])
                grades_list.controls.append(ft.Card(content=ft.Container(content=ft.Column([
                    ft.Row([ft.Text(subject, size=16, weight=ft.FontWeight.BOLD, expand=True), ft.Text(f"Ср: {avg:.1f}", size=14, color=ft.colors.PRIMARY)]),
                    ft.Text(f"Оценки: {marks_text}", size=13), ft.Text(f"Всего: {len(values)}", size=11, color=ft.colors.ON_SURFACE_VARIANT),
                ], spacing=5), padding=15), elevation=2))
        except Exception as e: grades_list.controls.append(ft.Text(f"Ошибка: {str(e)}", color=ft.colors.RED))
        target_card = ft.Card(content=ft.Container(content=ft.Column([
            ft.Text("🎯 Целевая средняя оценка", size=16, weight=ft.FontWeight.BOLD),
            ft.Slider(min=2, max=5, divisions=6, value=4.5, label="{value}"),
            ft.ElevatedButton("Рассчитать прогноз", icon=None, on_click=None),
        ], spacing=10), padding=15), elevation=2)

        main_content = ft.Container(
            content=ft.Column([target_card, grades_list], spacing=15, scroll=ft.ScrollMode.AUTO),
            padding=15 if not self.is_mobile else 8,
            expand=True,
        )

        self.appbar = ft.AppBar(
            title=ft.Text("Мои оценки"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="grades")],
                expand=True,
                spacing=0,
            )
        ]

    def build_teacher_view(self):
        self.category_dropdown = ft.Dropdown(label="Категория", value="homework", options=[
            ft.dropdown.Option("homework", "Домашнее"), ft.dropdown.Option("classwork", "Классная"),
            ft.dropdown.Option("quarterly", "Четвертная"), ft.dropdown.Option("annual", "Годовая"), ft.dropdown.Option("behavior", "Поведение"),
        ], width=200, on_change=self.on_category_change)
        self.students_table = ft.DataTable(
            columns=[ft.DataColumn(ft.Text("Ученик")), ft.DataColumn(ft.Text("Оценка")), ft.DataColumn(ft.Text("Комментарий"))],
            rows=[],
        )
        self.load_teacher_marks()

        table_container = ft.Container(
            content=self.students_table,
            scroll=ft.ScrollMode.AUTO if self.is_mobile else None,
        )

        self.appbar = ft.AppBar(
            title=ft.Text("Журнал"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Container(
                content=ft.Column([self.category_dropdown, ft.ElevatedButton(content=ft.Row([action_icon("add", size=18), ft.Text("  Добавить оценку")]), on_click=self.add_mark_dialog), ft.Divider(), table_container], scroll=ft.ScrollMode.AUTO),
                padding=15, expand=True,
            ),
        ]

    def load_teacher_marks(self):
        try:
            class_name = self.user.class_name
            if not class_name: return
            marks_res = supabase.get_marks(class_name=class_name, category=self.category_dropdown.value)
            marks = marks_res.data if hasattr(marks_res, 'data') else []
            self.students_table.rows = []
            for m in marks:
                student_name = m.get("profiles", {}).get("full_name", "Ученик")
                value = m.get("value", "")
                comment = m.get("comment", "")
                self.students_table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(student_name)), ft.DataCell(ft.Text(str(value))), ft.DataCell(ft.Text(comment or "-"))]))
            self.page.update()
        except Exception as e: print(f"Ошибка: {e}")

    def on_category_change(self, e): self.load_teacher_marks()

    def add_mark_dialog(self, e):
        def close_dlg(e): dlg.open = False; self.page.update()
        def save_mark(e):
            try:
                data = {"student_id": student_dropdown.value, "subject_id": self.user.subject_id, "value": float(value_field.value), "category": self.category_dropdown.value, "comment": comment_field.value, "teacher_id": self.user.user_id, "class_name": self.user.class_name}
                supabase.add_mark(data); close_dlg(e); self.load_teacher_marks(); self.page.show_snack_bar(ft.SnackBar(ft.Text("Оценка добавлена!")))
            except Exception as ex: self.page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {str(ex)}")))
        try:
            students_res = supabase.get_profiles_by_class(self.user.class_name or "")
            students = students_res.data if hasattr(students_res, 'data') else []
            student_options = [ft.dropdown.Option(s.get("id"), s.get("full_name", "Без имени")) for s in students if s.get("role") == "student"]
        except: student_options = []
        student_dropdown = ft.Dropdown(label="Ученик", options=student_options, width=300)
        value_field = ft.TextField(label="Оценка", width=100)
        comment_field = ft.TextField(label="Комментарий", multiline=True, min_lines=2)
        dlg = ft.AlertDialog(title=ft.Text("Добавить оценку"), content=ft.Column([student_dropdown, value_field, comment_field], tight=True, spacing=10), actions=[ft.TextButton("Отмена", on_click=close_dlg), ft.ElevatedButton("Сохранить", on_click=save_mark)])
        self.page.dialog = dlg; dlg.open = True; self.page.update()

    def build_parent_view(self):
        content = ft.Column(spacing=15)
        try:
            children_res = supabase.get_children(self.user.user_id)
            children = children_res.data if hasattr(children_res, 'data') else []
            if not children: content.controls.append(ft.Text("Нет детей", color=ft.colors.ON_SURFACE_VARIANT))
            else:
                for child in children:
                    child_name = child.get("full_name", "Ребёнок")
                    child_id = child.get("id")
                    marks_res = supabase.get_marks(student_id=child_id)
                    marks = marks_res.data if hasattr(marks_res, 'data') else []
                    subject_marks = defaultdict(list)
                    for m in marks: subject_marks[m.get("subjects", {}).get("name", "Неизвестно")].append(float(m.get("value", 0)))
                    child_content = ft.Column([ft.Text(f"👤 {child_name}", size=16, weight=ft.FontWeight.BOLD)])
                    for subject, values in subject_marks.items():
                        avg = sum(values) / len(values) if values else 0
                        child_content.controls.append(ft.Text(f"  {subject}: средний балл {avg:.1f} ({len(values)} оценок)"))
                    content.controls.append(ft.Card(content=ft.Container(content=child_content, padding=15), elevation=2))
        except Exception as e: content.controls.append(ft.Text(f"Ошибка: {str(e)}", color=ft.colors.RED))

        self.appbar = ft.AppBar(
            title=ft.Text("Успеваемость"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Container(content=content, padding=15, expand=True),
        ]
