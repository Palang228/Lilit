"""Профиль пользователя — адаптивный"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.navbar import BottomNavBar

class ProfileScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/profile")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        avatar = ft.CircleAvatar(
            content=ft.Text(self.user.full_name[0].upper() if self.user.full_name else "?", size=40),
            radius=50,
            bgcolor=ft.colors.PRIMARY,
        )

        info_card = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text(self.user.full_name, size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Роль: {self.user.role}", size=16, color=ft.colors.ON_SURFACE_VARIANT),
                    ft.Text(f"Класс: {self.user.class_name or 'Не назначен'}", size=14),
                    ft.Text(f"Email: {self.user.email}", size=14),
                ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
            ),
            elevation=2,
        )

        logout_btn = ft.ElevatedButton(
            "Выйти",
            icon=ft.icons.LOGOUT,
            color=ft.colors.ERROR,
            on_click=self.logout,
        )

        main_content = ft.Container(
            content=ft.Column([
                avatar, ft.Divider(), info_card, ft.Divider(), logout_btn,
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO),
            padding=20 if not self.is_mobile else 10,
            expand=True,
            alignment=ft.alignment.center,
        )

        self.appbar = ft.AppBar(title=ft.Text("Профиль"))

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="profile")],
                expand=True,
                spacing=0,
            )
        ]

    def logout(self, e):
        try: supabase.sign_out()
        except: pass
        app_state.clear()
        self.page.client_storage.remove("saved_accounts")
        self.page.go("/login")
