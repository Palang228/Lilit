"""Дашборд админа с PNG-иконками"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.custom_icons import action_icon

class AdminDashboard(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/admin")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.build_ui()

    def build_ui(self):
        greeting = ft.Text(f"Администрирование, {self.user.full_name}! ⚙️", size=24, weight=ft.FontWeight.BOLD)
        stats = ft.Row(
            [self._admin_card("👥", "Пользователей", "...", ft.colors.BLUE), self._admin_card("🏫", "Классов", "...", ft.colors.GREEN), self._admin_card("📚", "Предметов", "...", ft.colors.PURPLE)],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
        )
        users_card = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text("👤 Управление пользователями", size=16, weight=ft.FontWeight.BOLD),
                    ft.ElevatedButton(content=ft.Row([action_icon("add", size=18), ft.Text("  Создать пользователя")]), on_click=self.show_create_user),
                    ft.ElevatedButton(content=ft.Row([action_icon("check", size=18), ft.Text("  Список пользователей")]), on_click=lambda e: self.on_navigate("users")),
                ], spacing=10),
                padding=15,
            ),
            elevation=2,
        )
        self.controls = [
            ft.AppBar(title=ft.Text("A_ljurnal — Админ"), actions=[
                ft.Container(content=action_icon("logout", size=20), on_click=self.logout, padding=8, tooltip="Выйти"),
            ]),
            ft.Container(content=ft.Column([greeting, ft.Divider(), stats, ft.Divider(), users_card], spacing=15, scroll=ft.ScrollMode.AUTO), padding=20, expand=True),
        ]

    def _admin_card(self, emoji, label, value, color):
        return ft.Card(content=ft.Container(content=ft.Column([ft.Text(emoji, size=30), ft.Text(value, size=22, weight=ft.FontWeight.BOLD, color=color), ft.Text(label, size=12, color=ft.colors.ON_SURFACE_VARIANT)], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5), padding=15, width=100), elevation=2)

    def show_create_user(self, e):
        def close_dlg(e): dlg.open = False; self.page.update()
        def create(e):
            try:
                supabase.admin_create_user(email_field.value, password_field.value, {"full_name": name_field.value, "role": role_dropdown.value})
                close_dlg(e); self.page.show_snack_bar(ft.SnackBar(ft.Text("Пользователь создан!")))
            except Exception as ex: self.page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {str(ex)}")))
        email_field = ft.TextField(label="Email")
        password_field = ft.TextField(label="Пароль", password=True)
        name_field = ft.TextField(label="ФИО")
        role_dropdown = ft.Dropdown(label="Роль", options=[ft.dropdown.Option("student"), ft.dropdown.Option("teacher"), ft.dropdown.Option("parent"), ft.dropdown.Option("admin")])
        dlg = ft.AlertDialog(title=ft.Text("Создать пользователя"), content=ft.Column([email_field, password_field, name_field, role_dropdown], tight=True), actions=[ft.TextButton("Отмена", on_click=close_dlg), ft.ElevatedButton("Создать", on_click=create)])
        self.page.dialog = dlg; dlg.open = True; self.page.update()

    def logout(self, e):
        try: supabase.sign_out()
        except: pass
        app_state.clear()
        self.page.go("/login")
