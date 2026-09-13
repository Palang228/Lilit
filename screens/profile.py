"""Профиль пользователя."""
import flet as ft
from models.user import app_state
from services.supabase_client import supabase
from components.navbar import BottomNavBar

class ProfileScreen(ft.View):
    def __init__(self,page,on_navigate):
        super().__init__(route="/profile"); self.page=page; self.on_navigate=on_navigate; self.user=app_state.current_user; self.build_ui()
    def build_ui(self):
        name=self.user.full_name or "Пользователь"
        avatar=ft.CircleAvatar(content=ft.Text(name[0].upper(),size=36),radius=48)
        info=ft.Card(content=ft.Container(content=ft.Column([
            ft.Text(name,size=23,weight=ft.FontWeight.BOLD),
            ft.Text(f"Роль: {self.user.role}"),
            ft.Text(f"Класс: {self.user.class_name or 'Не назначен'}"),
            ft.Text(self.user.email)
        ],horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=8),padding=18))
        self.controls=[ft.Column([
            ft.AppBar(title=ft.Text("Профиль")),
            ft.Container(content=ft.Column([avatar,info,
                ft.ElevatedButton("Сменить аккаунт",icon=ft.icons.SWITCH_ACCOUNT,on_click=lambda e:self.switch_account()),
                ft.OutlinedButton("Выйти",icon=ft.icons.LOGOUT,on_click=self.logout)
            ],horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=14,scroll=ft.ScrollMode.AUTO),padding=20,expand=True),
            BottomNavBar(self.page,self.on_navigate,active_tab="profile")
        ],expand=True,spacing=0)]
    def switch_account(self):
        try:supabase.sign_out()
        except:pass
        app_state.clear(); self.page.go("/login")
    def logout(self,e):
        self.switch_account()
