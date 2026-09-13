"""Точка входа A_ljurnal."""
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
from screens.homework import HomeworkScreen
from screens.test_generator import TestGeneratorScreen

class LilitApp:
    def __init__(self,page):
        self.page=page
        page.title=f"{APP_NAME} v{APP_VERSION}"
        page.theme_mode=ft.ThemeMode.LIGHT
        page.theme=ft.Theme(color_scheme_seed=ft.colors.DEEP_PURPLE,use_material3=True)
        page.padding=0; page.window_width=1000; page.window_height=760
        page.window_min_width=360; page.window_min_height=640
        app_state.page=page
        page.on_route_change=self.on_route_change
        page.on_view_pop=self.on_view_pop
        page.go("/login")

    def _allowed(self, role, route):
        if not app_state.current_user: return route=="/login"
        if route.startswith("/admin"): return role=="admin"
        if route.startswith("/teacher"): return role=="teacher"
        if route.startswith("/parent"): return role=="parent"
        return True

    def on_route_change(self,e):
        route=e.route
        if route!="/login" and not app_state.current_user:
            self.page.go("/login"); return
        role=app_state.current_user.role if app_state.current_user else None
        if not self._allowed(role,route):
            self.page.go({"student":"/schedule","teacher":"/teacher","parent":"/parent","admin":"/admin"}.get(role,"/login")); return
        self.page.views.clear()
        screens={
            "/login":lambda:LoginScreen(self.page,self.on_login_success),
            "/student":lambda:StudentDashboard(self.page,self.on_navigate),
            "/teacher":lambda:TeacherDashboard(self.page,self.on_navigate),
            "/parent":lambda:ParentDashboard(self.page,self.on_navigate),
            "/admin":lambda:AdminDashboard(self.page,self.on_navigate),
            "/schedule":lambda:ScheduleScreen(self.page,self.on_navigate),
            "/grades":lambda:GradesScreen(self.page,self.on_navigate),
            "/ai_tutor":lambda:AITutorScreen(self.page,self.on_navigate),
            "/ai_homework":lambda:AIHomeworkChecker(self.page,self.on_navigate),
            "/leaderboard":lambda:LeaderboardScreen(self.page,self.on_navigate),
            "/profile":lambda:ProfileScreen(self.page,self.on_navigate),
            "/homework":lambda:HomeworkScreen(self.page,self.on_navigate),
            "/ai_test":lambda:TestGeneratorScreen(self.page,self.on_navigate),
        }
        factory=screens.get(route)
        self.page.views.append(factory() if factory else LoginScreen(self.page,self.on_login_success))
        self.page.update()

    def on_view_pop(self,e):
        if len(self.page.views)>1:
            self.page.views.pop()
            self.page.go(self.page.views[-1].route)
        else:
            self.page.go("/login")

    def on_login_success(self,role):
        self.page.go({"student":"/schedule","teacher":"/teacher","parent":"/parent","admin":"/admin"}.get(role,"/schedule"))

    def on_navigate(self,tab):
        role=app_state.current_user.role if app_state.current_user else "student"
        base={"student":"/schedule","teacher":"/teacher","parent":"/parent","admin":"/admin"}
        routes={"home":base.get(role,"/schedule"),"schedule":"/schedule","homework":"/homework",
                "grades":"/grades","ai_tutor":"/ai_tutor","ai_homework":"/ai_homework",
                "leaderboard":"/leaderboard","ai_test":"/ai_test","notifications":"/parent",
                "users":"/admin","classes":"/admin","profile":"/profile"}
        self.page.go(routes.get(tab,base.get(role,"/schedule")))

def main(page): LilitApp(page)
if __name__=="__main__": ft.app(target=main)
