"""Расписание — адаптивное с BottomNavBar внизу"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.navbar import BottomNavBar
from components.custom_icons import action_icon

class ScheduleScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/schedule")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.selected_day = 1
        self.schedule_list = ft.Column(spacing=5)
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб"]
        self.day_tabs = ft.Tabs(selected_index=0, on_change=self.on_day_change, tabs=[ft.Tab(text=d) for d in days])
        self.load_schedule(1)

        main_content = ft.Container(
            content=ft.Column([self.day_tabs, self.schedule_list], spacing=10, scroll=ft.ScrollMode.AUTO),
            padding=15 if not self.is_mobile else 8,
            expand=True,
        )

        self.appbar = ft.AppBar(title=ft.Text("Расписание"))

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="schedule")],
                expand=True,
                spacing=0,
            )
        ]

    def load_schedule(self, day_of_week: int):
        self.schedule_list.controls.clear()
        try:
            class_name = self.user.class_name
            if not class_name:
                self.schedule_list.controls.append(ft.Text("Класс не назначен", color=ft.colors.ON_SURFACE_VARIANT))
                self.page.update(); return
            res = supabase.get_timetable(class_name=class_name, day_of_week=day_of_week)
            data = res.data if hasattr(res, 'data') else []
            if not data:
                self.schedule_list.controls.append(ft.Text("Нет занятий", color=ft.colors.ON_SURFACE_VARIANT))
            else:
                for lesson in data:
                    num = lesson.get("lesson_number", "")
                    subject = lesson.get("subjects", {}).get("name", "Неизвестно")
                    self.schedule_list.controls.append(
                        ft.Card(content=ft.Container(content=ft.Row([
                            ft.Container(content=ft.Text(str(num), size=18, weight=ft.FontWeight.BOLD), width=40, alignment=ft.alignment.center),
                            ft.Column([ft.Text(subject, size=16, weight=ft.FontWeight.BOLD)], expand=True, spacing=2),
                            ft.Container(content=action_icon("check", size=18), padding=8, tooltip="Материалы"),
                        ], alignment=ft.MainAxisAlignment.START), padding=12), elevation=1))
        except Exception as e:
            self.schedule_list.controls.append(ft.Text(f"Ошибка: {str(e)}", color=ft.colors.RED))
        self.page.update()

    def on_day_change(self, e):
        self.selected_day = e.control.selected_index + 1
        self.load_schedule(self.selected_day)
