"""
A_ljurnal (Lilit MVP) — Умная образовательная платформа
Flet + Supabase + Google Gemini
"""
import flet as ft
from config import APP_NAME, APP_VERSION
from models.user import app_state
from screens.login import LoginScreen
from screens.dashboard_student import StudentDashboard
from screens.dashboard_teacher import TeacherDashboard
from screens.dashboard_parent import ParentDashboard
from screens.dashboard_admin import AdminDashboard
from screens.schedule import ScheduleScreen
from screens.grades import GradesScreen
from screens.ai_tutor import AITutorScreen
from screens.ai_homework_checker import AIHomeworkChecker
from screens.leaderboard import LeaderboardScreen
from screens.profile import ProfileScreen

class LilitApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = f"{APP_NAME} v{APP_VERSION}"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.theme = ft.Theme(color_scheme_seed=ft.colors.DEEP_PURPLE, use_material3=True)
        self.page.padding = 0
        self.page.window_width = 900
        self.page.window_height = 700
        self.page.window_min_width = 360
        self.page.window_min_height = 640

        app_state.page = page
        self.page.on_route_change = self.on_route_change
        self.page.on_view_pop = self.on_view_pop
        self.page.on_resized = self.on_resized
        self.page.go("/login")

    def on_resized(self, e):
        if self.page.views:
            self.page.update()

    def on_route_change(self, e: ft.RouteChangeEvent):
        route = e.route
        self.page.views.clear()

        if route == "/login":
            self.page.views.append(LoginScreen(self.page, self.on_login_success))
        elif route.startswith("/student"):
            self.page.views.append(StudentDashboard(self.page, self.on_navigate))
        elif route.startswith("/teacher"):
            self.page.views.append(TeacherDashboard(self.page, self.on_navigate))
        elif route.startswith("/parent"):
            self.page.views.append(ParentDashboard(self.page, self.on_navigate))
        elif route.startswith("/admin"):
            self.page.views.append(AdminDashboard(self.page, self.on_navigate))
        elif route == "/schedule":
            self.page.views.append(ScheduleScreen(self.page, self.on_navigate))
        elif route == "/grades":
            self.page.views.append(GradesScreen(self.page, self.on_navigate))
        elif route == "/ai_tutor":
            self.page.views.append(AITutorScreen(self.page, self.on_navigate))
        elif route == "/ai_homework":
            self.page.views.append(AIHomeworkChecker(self.page, self.on_navigate))
        elif route == "/leaderboard":
            self.page.views.append(LeaderboardScreen(self.page, self.on_navigate))
        elif route == "/profile":
            self.page.views.append(ProfileScreen(self.page, self.on_navigate))
        else:
            self.page.views.append(LoginScreen(self.page, self.on_login_success))

        self.page.update()

    def on_view_pop(self, e: ft.ViewPopEvent):
        self.page.views.pop()
        if self.page.views:
            top_view = self.page.views[-1]
            self.page.go(top_view.route)

    def on_login_success(self, role: str):
        # Ученик и учитель стартуют с расписания
        routes = {"student": "/schedule", "teacher": "/schedule", "parent": "/parent", "admin": "/admin"}
        self.page.go(routes.get(role, "/schedule"))

    def on_navigate(self, tab: str):
        user = app_state.current_user
        role = user.role if user else "student"
        base = {"student": "/schedule", "teacher": "/schedule", "parent": "/parent", "admin": "/admin"}
        route_map = {
            "home": base.get(role, "/schedule"),
            "schedule": "/schedule",
            "homework": "/grades",
            "grades": "/grades",
            "ai_tutor": "/ai_tutor",
            "ai_homework": "/ai_homework",
            "leaderboard": "/leaderboard",
            "ai_test": "/ai_tutor",
            "notifications": "/parent",
            "users": "/admin",
            "classes": "/admin",
            "profile": "/profile",
        }
        self.page.go(route_map.get(tab, base.get(role, "/schedule")))

def main(page: ft.Page):
    LilitApp(page)

if __name__ == "__main__":
    ft.app(target=main)
