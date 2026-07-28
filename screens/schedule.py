"""Расписание — стартовый экран для ученика и учителя, дни вертикально в рамках"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.navbar import BottomNavBar
from datetime import datetime, timedelta

DAYS_RU = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"]

class ScheduleScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/schedule")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.days_column = ft.Column(spacing=16, scroll=ft.ScrollMode.AUTO)
        self.build_ui()
        # Загружаем данные асинхронно — UI отрисуется сначала с прогрессом, потом подгрузит данные
        self.page.run_task(self._load_async)

    def build_ui(self):
        title = "Расписание"
        if self.user and self.user.role == "teacher" and self.user.class_name:
            title = f"Расписание — {self.user.class_name}"

        self.appbar = ft.AppBar(
            title=ft.Text(title),
            center_title=True,
            automatically_imply_leading=False,
        )

        # Индикатор загрузки на время подгрузки данных
        self.days_column.controls.append(
            ft.Container(
                content=ft.ProgressRing(),
                alignment=ft.alignment.center,
                padding=50,
            )
        )

        main_content = ft.Container(
            content=self.days_column,
            padding=16,
            expand=True,
        )

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="schedule")],
                expand=True,
                spacing=0,
            )
        ]

    async def _load_async(self):
        """Асинхронная загрузка — UI уже отрисован, не блокируем и не ломаем отрисовку"""
        try:
            if self.user and self.user.role == "teacher":
                self._load_teacher_week()
            else:
                self._load_student_week()
        except Exception as e:
            self.days_column.controls.clear()
            self.days_column.controls.append(
                ft.Text(f"Ошибка загрузки: {str(e)}", color=ft.colors.RED)
            )
        self.page.update()

    def _load_student_week(self):
        self.days_column.controls.clear()
        if not self.user or not self.user.class_name:
            self.days_column.controls.append(
                ft.Text("Класс не назначен", color=ft.colors.ON_SURFACE_VARIANT)
            )
            return

        hw_res = supabase.get_homeworks(class_name=self.user.class_name)
        homeworks = hw_res.data if hasattr(hw_res, "data") else []
        marks_res = supabase.get_marks(student_id=self.user.user_id)
        marks = marks_res.data if hasattr(marks_res, "data") else []
        sub_res = supabase.get_submissions(student_id=self.user.user_id)
        submissions = sub_res.data if hasattr(sub_res, "data") else []

        today = datetime.now()
        monday = today - timedelta(days=today.weekday())

        for day_idx in range(6):
            day_num = day_idx + 1
            date_str = (monday + timedelta(days=day_idx)).strftime("%d.%m")
            tt_res = supabase.get_timetable(class_name=self.user.class_name, day_of_week=day_num)
            lessons = tt_res.data if hasattr(tt_res, "data") else []
            card = self._build_student_day(day_idx, date_str, lessons, homeworks, marks, submissions)
            self.days_column.controls.append(card)

    def _build_student_day(self, day_idx, date_str, lessons, homeworks, marks, submissions):
        day_name = DAYS_RU[day_idx]
        rows = []

        if not lessons:
            rows.append(ft.Text("Нет занятий", size=13, color=ft.colors.ON_SURFACE_VARIANT))
        else:
            for lesson in lessons:
                num = lesson.get("lesson_number", "")
                subject_name = lesson.get("subjects", {}).get("name", "Неизвестно")
                subject_id = lesson.get("subject_id")

                hw_text = ""
                hw_id = None
                for hw in homeworks:
                    if hw.get("subject_id") == subject_id:
                        hw_text = hw.get("topic", "")
                        hw_id = hw.get("id")
                        break

                subject_marks = [
                    float(m.get("value", 0))
                    for m in marks
                    if m.get("subject_id") == subject_id
                ][:2]

                submitted = any(
                    s.get("homework_id") == hw_id for s in submissions
                ) if hw_id else False

                mark_boxes = []
                for val in subject_marks:
                    mark_boxes.append(
                        ft.Container(
                            content=ft.Text(str(int(val)), size=14, weight=ft.FontWeight.BOLD),
                            width=36, height=36,
                            border=ft.border.all(1.5, ft.colors.OUTLINE),
                            border_radius=6,
                            alignment=ft.alignment.center,
                        )
                    )
                while len(mark_boxes) < 2:
                    mark_boxes.append(ft.Container(width=36, height=36))

                if hw_id and not submitted:
                    btn = ft.TextButton(
                        "отправить",
                        style=ft.ButtonStyle(
                            padding=ft.padding.symmetric(horizontal=8, vertical=4),
                            text_style=ft.TextStyle(size=12),
                        ),
                        on_click=lambda e, hid=hw_id: self._go_homework(hid),
                    )
                elif hw_id and submitted:
                    btn = ft.TextButton(
                        "ответить",
                        style=ft.ButtonStyle(
                            padding=ft.padding.symmetric(horizontal=8, vertical=4),
                            text_style=ft.TextStyle(size=12),
                        ),
                        on_click=lambda e, hid=hw_id: self._go_homework(hid),
                    )
                else:
                    btn = ft.Container(height=32)

                rows.append(
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Text(str(num), size=18, weight=ft.FontWeight.BOLD),
                                width=32, alignment=ft.alignment.center,
                            ),
                            ft.Column(
                                [
                                    ft.Text(subject_name, size=15, weight=ft.FontWeight.BOLD),
                                    ft.Text(hw_text, size=12, color=ft.colors.ON_SURFACE_VARIANT) if hw_text else ft.Container(),
                                ],
                                expand=True, spacing=2,
                            ),
                            ft.Column(
                                [ft.Row(mark_boxes, spacing=6), btn],
                                horizontal_alignment=ft.CrossAxisAlignment.END, spacing=4,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.START,
                    )
                )
                rows.append(ft.Divider(height=8, color=ft.colors.TRANSPARENT))

        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(f"{day_name} {date_str}", size=16, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Divider(height=8),
                    ft.Column(rows, spacing=0),
                ],
                spacing=8,
            ),
            padding=16,
            border=ft.border.all(1.5, ft.colors.OUTLINE),
            border_radius=16,
            bgcolor=ft.colors.SURFACE,
        )

    def _load_teacher_week(self):
        self.days_column.controls.clear()
        if not self.user or not self.user.class_name:
            self.days_column.controls.append(
                ft.Text("Класс не назначен", color=ft.colors.ON_SURFACE_VARIANT)
            )
            return

        # Загружаем всё расписание класса учителя за один запрос
        tt_res = supabase.get_timetable(class_name=self.user.class_name)
        all_lessons = tt_res.data if hasattr(tt_res, "data") else []

        lessons_by_day = {i: [] for i in range(1, 7)}
        for lesson in all_lessons:
            dow = lesson.get("day_of_week", 1)
            if 1 <= dow <= 6:
                lessons_by_day[dow].append(lesson)

        for day_idx in range(6):
            day_num = day_idx + 1
            day_name = DAYS_RU[day_idx]
            lessons = lessons_by_day.get(day_num, [])
            card = self._build_teacher_day(day_name, lessons)
            self.days_column.controls.append(card)

    def _build_teacher_day(self, day_name, lessons):
        rows = []

        if not lessons:
            rows.append(ft.Text("Нет занятий", size=13, color=ft.colors.ON_SURFACE_VARIANT))
        else:
            for lesson in lessons:
                num = lesson.get("lesson_number", "")
                subject_name = lesson.get("subjects", {}).get("name", "Неизвестно")
                subject_id = lesson.get("subject_id")

                rows.append(
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Text(str(num), size=18, weight=ft.FontWeight.BOLD),
                                width=32, alignment=ft.alignment.center,
                            ),
                            ft.Column(
                                [
                                    ft.Text(subject_name, size=15, weight=ft.FontWeight.BOLD),
                                    ft.Text(self.user.class_name, size=12, color=ft.colors.ON_SURFACE_VARIANT),
                                ],
                                expand=True, spacing=2,
                            ),
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            ft.TextButton(
                                                "Журнал",
                                                style=ft.ButtonStyle(
                                                    padding=ft.padding.symmetric(horizontal=10, vertical=4),
                                                    text_style=ft.TextStyle(size=12),
                                                ),
                                                on_click=lambda e, sid=subject_id: self._go_grades(sid),
                                            ),
                                            ft.TextButton(
                                                "ДЗ",
                                                style=ft.ButtonStyle(
                                                    padding=ft.padding.symmetric(horizontal=10, vertical=4),
                                                    text_style=ft.TextStyle(size=12),
                                                ),
                                                on_click=lambda e: self.on_navigate("homework"),
                                            ),
                                        ],
                                        spacing=4,
                                    ),
                                ],
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.START,
                    )
                )
                rows.append(ft.Divider(height=8, color=ft.colors.TRANSPARENT))

        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(day_name, size=16, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Divider(height=8),
                    ft.Column(rows, spacing=0),
                ],
                spacing=8,
            ),
            padding=16,
            border=ft.border.all(1.5, ft.colors.OUTLINE),
            border_radius=16,
            bgcolor=ft.colors.SURFACE,
        )

    def _go_homework(self, homework_id: str):
        self.on_navigate("ai_homework")

    def _go_grades(self, subject_id: str = None):
        self.on_navigate("grades")
