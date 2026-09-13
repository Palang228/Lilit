"""Дашборд учителя — с нижним навбаром"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.navbar import BottomNavBar

class TeacherDashboard(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/teacher")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.build_ui()

    def build_ui(self):
        greeting = ft.Text(f"Здравствуйте, {self.user.full_name}! 👨‍🏫", size=24, weight=ft.FontWeight.BOLD)

        classes_card = ft.Card(
            content=ft.Container(
                content=ft.Column([ft.Text("📋 Мои классы", size=16, weight=ft.FontWeight.BOLD), self._build_classes()], spacing=5),
                padding=15,
            ),
            elevation=2,
        )

        actions = ft.Row(
            [
                ft.ElevatedButton(content=ft.Row([ft.Icon(ft.icons.ADD, size=18), ft.Text("  Выдать ДЗ")]), on_click=lambda e: self.on_navigate("homework")),
                ft.ElevatedButton(content=ft.Row([ft.Icon(ft.icons.CHECK, size=18), ft.Text("  Поставить оценку")]), on_click=lambda e: self.on_navigate("grades")),
                ft.ElevatedButton(content=ft.Row([ft.Icon(ft.icons.SEND, size=18), ft.Text("  Сгенерировать тест")]), on_click=lambda e: self.on_navigate("ai_test")),
            ],
            wrap=True, spacing=10,
        )

        unchecked = ft.Card(
            content=ft.Container(
                content=ft.Column([ft.Text("🔍 Непроверенные работы", size=16, weight=ft.FontWeight.BOLD), self._build_unchecked()], spacing=0),
                padding=15,
            ),
            elevation=2,
        )

        main_content = ft.Container(
            content=ft.Column(
                [greeting, ft.Divider(), classes_card, ft.Divider(), actions, ft.Divider(), unchecked],
                spacing=15, scroll=ft.ScrollMode.AUTO,
            ),
            padding=20,
            expand=True,
        )

        self.appbar = ft.AppBar(title=ft.Text("A_ljurnal — Учитель"), actions=[ft.IconButton(ft.icons.LOGOUT, tooltip="Выйти", on_click=self.logout)])

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="teacher")],
                expand=True,
                spacing=0,
            )
        ]

    def _build_classes(self):
        try:
            if self.user.class_name: return ft.Text(f"Класс: {self.user.class_name}", size=14)
            return ft.Text("Классы загружаются...", color=ft.colors.ON_SURFACE_VARIANT)
        except: return ft.Text("Ошибка", color=ft.colors.RED)

    def _build_unchecked(self):
        try:
            sub_res = supabase.get_submissions()
            subs = sub_res.data if hasattr(sub_res, "data") else []
            unchecked = [s for s in subs if s.get("status") == "submitted"]
            if not unchecked: return ft.Text("Все работы проверены! 🎉", color=ft.colors.GREEN)
            items = []
            for s in unchecked[:3]:
                student = s.get("profiles", {}).get("full_name", "Ученик")
                hw = s.get("homeworks", {}).get("topic", "Задание")
                items.append(ft.ListTile(leading=ft.Icon(ft.icons.WARNING, color=ft.colors.ORANGE, size=20), title=ft.Text(f"{student} — {hw}"), trailing=ft.TextButton("Проверить")))
            return ft.Column(items, spacing=0)
        except: return ft.Text("Ошибка загрузки", color=ft.colors.ON_SURFACE_VARIANT)

    def logout(self, e):
        try: supabase.sign_out()
        except: pass
        app_state.clear()
        self.page.go("/login")
