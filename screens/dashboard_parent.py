"""Дашборд родителя"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase

class ParentDashboard(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/parent")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.build_ui()

    def build_ui(self):
        greeting = ft.Text(f"Здравствуйте, {self.user.full_name}! 👨‍👩‍👧", size=24, weight=ft.FontWeight.BOLD)

        children_card = ft.Card(
            content=ft.Container(
                content=ft.Column([ft.Text("👶 Мои дети", size=16, weight=ft.FontWeight.BOLD), self._build_children()], spacing=0),
                padding=15,
            ),
            elevation=2,
        )

        notifications = ft.Card(
            content=ft.Container(
                content=ft.Column([ft.Text("🔔 Уведомления", size=16, weight=ft.FontWeight.BOLD), self._build_notifications()], spacing=0),
                padding=15,
            ),
            elevation=2,
        )

        self.controls = [
            ft.AppBar(title=ft.Text("A_ljurnal — Родитель"), actions=[
                ft.Container(content=ft.Icon(ft.icons.LOGOUT, size=20), on_click=self.logout, padding=8, tooltip="Выйти"),
            ]),
            ft.Container(
                content=ft.Column([greeting, ft.Divider(), children_card, ft.Divider(), notifications], spacing=15, scroll=ft.ScrollMode.AUTO),
                padding=20, expand=True,
            ),
        ]

    def _build_children(self):
        try:
            children_res = supabase.get_children(self.user.user_id)
            children = children_res.data if hasattr(children_res, "data") else []
            if not children: return ft.Text("Нет привязанных детей", color=ft.colors.ON_SURFACE_VARIANT)
            items = []
            for child in children:
                name = child.get("full_name", "Ребёнок")
                class_name = child.get("class_name", "")
                marks_res = supabase.get_marks(student_id=child.get("id"))
                marks = marks_res.data if hasattr(marks_res, "data") else []
                avg = sum(float(m.get("value", 0)) for m in marks) / len(marks) if marks else 0
                items.append(ft.ListTile(
                    leading=ft.CircleAvatar(content=ft.Text(name[0]), bgcolor=ft.colors.BLUE),
                    title=ft.Text(name), subtitle=ft.Text(f"{class_name} класс | Средний балл: {avg:.1f}"),
                    trailing=ft.IconButton(ft.icons.TRENDING_UP),
                ))
            return ft.Column(items, spacing=0)
        except Exception as e: return ft.Text(f"Ошибка: {str(e)}", color=ft.colors.RED)

    def _build_notifications(self):
        try:
            notif_res = supabase.get_notifications(self.user.user_id)
            notifs = notif_res.data if hasattr(notif_res, "data") else []
            if not notifs: return ft.Text("Нет новых уведомлений", color=ft.colors.ON_SURFACE_VARIANT)
            items = []
            for n in notifs[:5]:
                msg = n.get("message", "")
                is_read = n.get("is_read", False)
                icon = ft.icons.CHECK_CIRCLE if is_read else ft.icons.WARNING
                icon_color = ft.colors.GREEN if is_read else ft.colors.ORANGE
                items.append(ft.ListTile(leading=ft.Icon(icon, color=icon_color, size=20), title=ft.Text(msg, size=13)))
            return ft.Column(items, spacing=0)
        except: return ft.Text("Ошибка загрузки", color=ft.colors.ON_SURFACE_VARIANT)

    def logout(self, e):
        try: supabase.sign_out()
        except: pass
        app_state.clear()
        self.page.go("/login")
