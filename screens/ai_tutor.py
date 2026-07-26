"""AI Тьютор — адаптивный с BottomNavBar"""
import flet as ft
from models.user import app_state
from services.gemini_service import gemini
from components.custom_icons import action_icon
from components.navbar import BottomNavBar

class AITutorScreen(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/ai_tutor")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        field_width = min(350, (self.page.width or 360) * 0.9)

        self.topic_input = ft.TextField(
            label="Тема или вопрос",
            hint_text="Например: 'Как решить квадратное уравнение?'",
            multiline=True, min_lines=2, max_lines=4,
            width=field_width,
        )
        self.context_input = ft.TextField(
            label="Контекст (опционально)",
            hint_text="Вставьте текст параграфа...",
            multiline=True, min_lines=3, max_lines=6,
            width=field_width,
        )
        self.response_text = ft.Markdown(
            "Здесь появится объяснение...",
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
        )
        self.loading = ft.ProgressRing(visible=False)

        ask_button = ft.ElevatedButton(
            content=ft.Row([action_icon("send", size=20), ft.Text("  Объясни мне!")]),
            on_click=self.ask_ai,
            style=ft.ButtonStyle(padding=ft.padding.symmetric(horizontal=30, vertical=15)),
        )

        main_content = ft.Container(
            content=ft.Column([
                ft.Text("🎓 Задай вопрос AI-репетитору", size=20, weight=ft.FontWeight.BOLD),
                ft.Text("Объяснит простыми словами с аналогиями.", size=12, color=ft.colors.ON_SURFACE_VARIANT),
                self.topic_input, self.context_input,
                ft.Row([ask_button, self.loading], spacing=15, wrap=True),
                ft.Divider(),
                ft.Container(content=self.response_text, padding=15, bgcolor=ft.colors.SURFACE_VARIANT, border_radius=10, expand=True),
            ], spacing=15, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20 if not self.is_mobile else 10,
            expand=True,
            alignment=ft.alignment.top_center,
        )

        self.appbar = ft.AppBar(
            title=ft.Text("AI Тьютор"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="ai_tutor")],
                expand=True,
                spacing=0,
            )
        ]

    def ask_ai(self, e):
        topic = self.topic_input.value
        context = self.context_input.value or ""
        if not topic:
            self.page.show_snack_bar(ft.SnackBar(ft.Text("Введите тему!"))); return
        self.loading.visible = True; self.page.update()
        try:
            response = gemini.tutor_explain(topic, context)
            self.response_text.value = response
        except Exception as ex: self.response_text.value = f"Ошибка: {str(ex)}"
        self.loading.visible = False; self.page.update()
