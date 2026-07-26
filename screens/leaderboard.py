"""Рейтинг класса — адаптивный с BottomNavBar"""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.custom_icons import action_icon
from components.navbar import BottomNavBar

class LeaderboardScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/leaderboard")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        leaderboard_list = ft.Column(spacing=5)
        my_xp = 0; my_place = 0
        try:
            if self.user.class_name:
                students_res = supabase.get_profiles_by_class(self.user.class_name)
                students = students_res.data if hasattr(students_res, 'data') else []
                student_xp = []
                for s in students:
                    if s.get("role") == "student":
                        xp_res = supabase.get_student_total_xp(s.get("id"))
                        xp_data = xp_res.data if hasattr(xp_res, 'data') else []
                        total_xp = sum(int(x.get("xp_amount", 0)) for x in xp_data)
                        sub_res = supabase.get_submissions(student_id=s.get("id"))
                        subs = sub_res.data if hasattr(sub_res, 'data') else []
                        hw_done = len([x for x in subs if x.get("status") == "checked"])
                        student_xp.append({"name": s.get("full_name", "Ученик"), "xp": total_xp, "hw_done": hw_done, "tests": len(subs), "id": s.get("id")})
                student_xp.sort(key=lambda x: x["xp"], reverse=True)
                for i, s in enumerate(student_xp):
                    rank = i + 1
                    rank_icon = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else str(rank)
                    is_me = s["id"] == self.user.user_id
                    if is_me: my_xp = s["xp"]; my_place = rank
                    leaderboard_list.controls.append(ft.Card(content=ft.Container(content=ft.Row([
                        ft.Text(rank_icon, size=20, width=40),
                        ft.CircleAvatar(content=ft.Text(s["name"][0]), bgcolor=ft.colors.PRIMARY if is_me else ft.colors.SURFACE_VARIANT, foreground_color=ft.colors.ON_PRIMARY if is_me else ft.colors.ON_SURFACE_VARIANT),
                        ft.Column([ft.Text(s["name"], size=15, weight=ft.FontWeight.BOLD), ft.Text(f"✅ ДЗ: {s['hw_done']} | 🧪 Тесты: {s['tests']}", size=11, color=ft.colors.ON_SURFACE_VARIANT)], expand=True, spacing=2),
                        ft.Container(content=ft.Text(f"{s['xp']} XP", weight=ft.FontWeight.BOLD, color=ft.colors.AMBER), padding=ft.padding.symmetric(horizontal=10, vertical=5), bgcolor=ft.colors.AMBER.with_opacity(0.1), border_radius=20),
                    ], alignment=ft.MainAxisAlignment.START), padding=12, bgcolor=ft.colors.PRIMARY_CONTAINER if is_me else None), elevation=2 if is_me else 1))
        except Exception as e: leaderboard_list.controls.append(ft.Text(f"Ошибка: {str(e)}", color=ft.colors.RED))

        my_stats = ft.Card(content=ft.Container(content=ft.Column([
            ft.Text("📊 Моя статистика", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([self._stat_item("🎯", "Место", str(my_place) if my_place else "-"), self._stat_item("⭐", "XP", str(my_xp)), self._stat_item("🔥", "Серия", "7 дней")], alignment=ft.MainAxisAlignment.SPACE_EVENLY, wrap=True),
        ], spacing=10), padding=15), elevation=2)

        main_content = ft.Container(
            content=ft.Column([my_stats, ft.Divider(), ft.Text("Топ учеников", size=18, weight=ft.FontWeight.BOLD), leaderboard_list], spacing=15, scroll=ft.ScrollMode.AUTO),
            padding=15 if not self.is_mobile else 8,
            expand=True,
        )

        self.appbar = ft.AppBar(
            title=ft.Text("🏆 Рейтинг класса"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="leaderboard")],
                expand=True,
                spacing=0,
            )
        ]

    def _stat_item(self, icon, label, value):
        return ft.Column([ft.Text(icon, size=24), ft.Text(value, size=18, weight=ft.FontWeight.BOLD), ft.Text(label, size=11, color=ft.colors.ON_SURFACE_VARIANT)], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)
