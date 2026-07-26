"""Нижняя навигационная панель с 3 иконками без текста"""
import flet as ft
from models.user import app_state

class BottomNavBar(ft.Container):
    def __init__(self, page: ft.Page, on_navigate, active_tab: str = "ai_tutor"):
        self.page = page
        self.on_navigate = on_navigate
        self.active_tab = active_tab

        nav_items = [
            ("ai_tutor", ft.icons.PSYCHOLOGY),
            ("schedule", ft.icons.CALENDAR_TODAY),
            ("profile", ft.icons.PERSON),
        ]

        buttons = []
        for key, icon in nav_items:
            is_active = key == self.active_tab

            if is_active:
                btn = ft.Container(
                    content=ft.Icon(icon, color=ft.colors.ON_PRIMARY, size=28),
                    width=50, height=50, border_radius=25,
                    bgcolor=ft.colors.PRIMARY_CONTAINER,
                    alignment=ft.alignment.center,
                    animate=ft.animation.Animation(200, ft.AnimationCurve.EASE_OUT),
                )
            else:
                btn = ft.Container(
                    content=ft.Icon(icon, color=ft.colors.ON_SURFACE_VARIANT, size=28),
                    width=50, height=50, border_radius=25,
                    alignment=ft.alignment.center,
                    on_click=lambda e, k=key: self.on_navigate(k),
                )
            buttons.append(btn)

        super().__init__(
            content=ft.Row(buttons, alignment=ft.MainAxisAlignment.SPACE_EVENLY),
            padding=ft.padding.symmetric(vertical=12),
            bgcolor=ft.colors.SURFACE,
            border_radius=ft.border_radius.only(top_left=24, top_right=24),
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=12, color=ft.colors.SHADOW, offset=ft.Offset(0, -4)),
        )
