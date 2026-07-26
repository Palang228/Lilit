"""Экран авторизации с автовходом"""
import flet as ft
from services.supabase_client import supabase
from models.user import UserSession, app_state
import json

class LoginScreen(ft.View):
    def __init__(self, page: ft.Page, on_login_success):
        super().__init__(route="/login")
        self.page = page
        self.on_login_success = on_login_success
        
        # Проверяем автовход
        saved = self.page.client_storage.get("saved_accounts") or "[]"
        accounts = json.loads(saved)
        
        if accounts and len(accounts) > 0:
            # Автовход по последнему аккаунту
            last_account = accounts[-1]
            self.auto_login(last_account)
            return  # Не показываем UI вообще
        
        # Если нет сохранённых — показываем форму входа
        self.build_login_ui()
    
    def auto_login(self, account: dict):
        """Автоматический вход без показа экрана"""
        try:
            auth = supabase.sign_in(account["email"], account.get("password", ""))
            user = auth.user
            
            profile_res = supabase.get_profile(user.id)
            profile = profile_res.data
            
            session = UserSession(
                user_id=user.id,
                email=user.email,
                full_name=profile.get("full_name", "Пользователь"),
                role=profile.get("role", "student"),
                class_name=profile.get("class_name"),
                subject_id=profile.get("subject_id"),
                parent_id=profile.get("parent_id"),
                avatar_url=profile.get("avatar_url"),
                phone=profile.get("phone"),
                metadata=profile,
            )
            app_state.set_user(session)
            self.on_login_success(session.role)
            
        except Exception as ex:
            # Автовход не сработал — показываем форму
            print(f"Автовход не удался: {ex}")
            self.build_login_ui()
    
    def build_login_ui(self):
        """Строим UI только если автовход не сработал"""
        self.email = ft.TextField(
            label="📧 Email",
            keyboard_type=ft.KeyboardType.EMAIL,
            width=320,
        )
        self.password = ft.TextField(
            label="🔒 Пароль",
            password=True,
            can_reveal_password=True,
            width=320,
        )
        self.error_text = ft.Text(color=ft.colors.RED_400, size=12)
        self.loading = ft.ProgressRing(visible=False, width=20, height=20)
        
        saved = self.page.client_storage.get("saved_accounts") or "[]"
        self.saved_accounts = json.loads(saved)
        
        saved_accounts_ui = []
        if self.saved_accounts:
            saved_accounts_ui.append(ft.Text("Быстрый вход:", size=14, weight=ft.FontWeight.BOLD))
            for acc in self.saved_accounts:
                saved_accounts_ui.append(
                    ft.ListTile(
                        leading=ft.CircleAvatar(
                            content=ft.Text(acc.get("full_name", "?")[0].upper()),
                            bgcolor=ft.colors.PRIMARY,
                        ),
                        title=ft.Text(acc.get("full_name", "Пользователь")),
                        subtitle=ft.Text(acc.get("role", "student")),
                        trailing=ft.IconButton(
                            icon=ft.icons.LOGIN,
                            on_click=lambda e, a=acc: self.quick_login(a),
                        ),
                    )
                )
        
        self.controls = [
            ft.AppBar(title=ft.Text("A_ljurnal — Вход")),
            ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.icons.SCHOOL, size=80, color=ft.colors.PRIMARY),
                        ft.Text("A_ljurnal", size=32, weight=ft.FontWeight.BOLD),
                        ft.Text("Умная образовательная платформа", size=14, color=ft.colors.ON_SURFACE_VARIANT),
                        ft.Divider(height=20),
                        *saved_accounts_ui,
                        ft.Divider(height=20) if saved_accounts_ui else ft.Container(),
                        self.email,
                        self.password,
                        self.error_text,
                        ft.ElevatedButton(
                            "Войти",
                            icon=ft.icons.LOGIN,
                            width=320,
                            on_click=self.do_login,
                        ),
                        ft.Row([self.loading], alignment=ft.MainAxisAlignment.CENTER),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
                padding=30,
                alignment=ft.alignment.center,
                expand=True,
            ),
        ]
    
    def quick_login(self, account):
        self.email.value = account.get("email", "")
        self.password.value = account.get("password", "")
        self.do_login(None)
    
    def do_login(self, e):
        self.error_text.value = ""
        self.loading.visible = True
        self.page.update()
        try:
            auth = supabase.sign_in(self.email.value, self.password.value)
            user = auth.user
            
            profile_res = supabase.get_profile(user.id)
            profile = profile_res.data
            
            session = UserSession(
                user_id=user.id,
                email=user.email,
                full_name=profile.get("full_name", "Пользователь"),
                role=profile.get("role", "student"),
                class_name=profile.get("class_name"),
                subject_id=profile.get("subject_id"),
                parent_id=profile.get("parent_id"),
                avatar_url=profile.get("avatar_url"),
                phone=profile.get("phone"),
                metadata=profile,
            )
            app_state.set_user(session)
            
            # Сохраняем аккаунт
            existing = [a for a in self.saved_accounts if a.get("user_id") == user.id]
            if not existing:
                self.saved_accounts.append({
                    "user_id": user.id,
                    "email": user.email,
                    "full_name": session.full_name,
                    "role": session.role,
                    "class_name": session.class_name,
                    "password": self.password.value,
                })
                self.page.client_storage.set("saved_accounts", json.dumps(self.saved_accounts))
            
            self.loading.visible = False
            self.on_login_success(session.role)
            
        except Exception as ex:
            self.loading.visible = False
            self.error_text.value = f"Ошибка входа: {str(ex)}"
            self.page.update()