"""AI Проверка ДЗ по фото — адаптивная с BottomNavBar"""
import flet as ft
from models.user import app_state
from services.gemini_service import gemini
from services.supabase_client import supabase
from components.custom_icons import action_icon, status_icon
from components.navbar import BottomNavBar
import base64

class AIHomeworkChecker(ft.View):
    def __init__(self, page: ft.Page, on_navigate):
        super().__init__(route="/ai_homework")
        self.page = page
        self.on_navigate = on_navigate
        self.user = app_state.current_user
        self.image_bytes = None
        self.is_mobile = (page.width or 360) < 600
        self.build_ui()

    def build_ui(self):
        field_width = min(350, (self.page.width or 360) * 0.9)

        self.homework_dropdown = ft.Dropdown(label="Выберите задание", options=[], width=field_width)
        self.load_homeworks()

        self.file_picker = ft.FilePicker(on_result=self.on_file_picked)
        self.page.overlay.append(self.file_picker)

        self.image_preview = ft.Image(src="", width=field_width, height=200, fit=ft.ImageFit.COVER, border_radius=10, visible=False)

        self.score_text = ft.Text("Оценка: --/100", size=24, weight=ft.FontWeight.BOLD)
        self.feedback_text = ft.Text("")
        self.errors_list = ft.Column()
        self.tasks_list = ft.Column()

        self.result_card = ft.Card(
            visible=False,
            content=ft.Container(
                content=ft.Column([
                    ft.Text("📊 Результат проверки", size=18, weight=ft.FontWeight.BOLD),
                    self.score_text, ft.Divider(),
                    ft.Text("💬 Отзыв AI:", weight=ft.FontWeight.BOLD), self.feedback_text, ft.Divider(),
                    ft.Text("❌ Найденные ошибки:", weight=ft.FontWeight.BOLD), self.errors_list, ft.Divider(),
                    ft.Text("📝 Микро-задания:", weight=ft.FontWeight.BOLD), self.tasks_list,
                ], spacing=10, scroll=ft.ScrollMode.AUTO),
                padding=20,
            ),
            elevation=3,
        )

        self.loading = ft.ProgressRing(visible=False)

        upload_btn = ft.ElevatedButton(
            content=ft.Row([action_icon("camera", size=20), ft.Text("  Загрузить фото тетради")]),
            on_click=lambda e: self.file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE),
        )
        check_btn = ft.ElevatedButton(
            content=ft.Row([action_icon("check", size=20), ft.Text("  Проверить с AI")]),
            on_click=self.check_homework,
            style=ft.ButtonStyle(padding=ft.padding.symmetric(horizontal=30, vertical=15)),
        )

        main_content = ft.Container(
            content=ft.Column([
                ft.Text("📸 Загрузи фото выполненного задания", size=20, weight=ft.FontWeight.BOLD),
                ft.Text("AI распознает текст и даст персональный отзыв.", size=12, color=ft.colors.ON_SURFACE_VARIANT),
                self.homework_dropdown, upload_btn, self.image_preview,
                ft.Row([check_btn, self.loading], spacing=15, wrap=True), self.result_card,
            ], spacing=15, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20 if not self.is_mobile else 10,
            expand=True,
            alignment=ft.alignment.top_center,
        )

        self.appbar = ft.AppBar(
            title=ft.Text("AI Проверка ДЗ"),
            leading=ft.Container(content=action_icon("back", size=20), on_click=lambda e: self.on_navigate("home"), padding=8),
        )

        self.controls = [
            ft.Column(
                [main_content, BottomNavBar(self.page, self.on_navigate, active_tab="ai_homework")],
                expand=True,
                spacing=0,
            )
        ]

    def load_homeworks(self):
        try:
            if self.user.class_name:
                res = supabase.get_homeworks(class_name=self.user.class_name)
                homeworks = res.data if hasattr(res, 'data') else []
                self.homework_dropdown.options = [ft.dropdown.Option(hw.get("id"), hw.get("topic", "Без названия")) for hw in homeworks]
        except Exception as e: print(f"Ошибка: {e}")

    def on_file_picked(self, e):
        if e.files and len(e.files) > 0:
            file = e.files[0]
            with open(file.path, "rb") as f: self.image_bytes = f.read()
            b64 = base64.b64encode(self.image_bytes).decode()
            self.image_preview.src_base64 = b64
            self.image_preview.visible = True
            self.page.update()

    def check_homework(self, e):
        if not self.image_bytes: self.page.show_snack_bar(ft.SnackBar(ft.Text("Сначала загрузите фото!"))); return
        if not self.homework_dropdown.value: self.page.show_snack_bar(ft.SnackBar(ft.Text("Выберите задание!"))); return
        self.loading.visible = True; self.page.update()
        try:
            hw_res = supabase.get_homework(self.homework_dropdown.value)
            hw = hw_res.data if hasattr(hw_res, 'data') else {}
            subject_name = hw.get("subjects", {}).get("name", "")
            topic = hw.get("topic", "")
            result = gemini.check_homework(self.image_bytes, subject_name, topic)
            score = result.get('score', 0)

            try:
                file_path = f"homeworks/{self.user.user_id}/{self.homework_dropdown.value}.jpg"
                supabase.upload_file("homeworks", file_path, self.image_bytes)
                photo_url = supabase.get_public_url("homeworks", file_path)
                supabase.submit_homework({
                    "homework_id": self.homework_dropdown.value, "student_id": self.user.user_id,
                    "photo_url": photo_url, "ai_feedback": result.get('ai_feedback', ''),
                    "extra_tasks": result.get('extra_tasks', []), "score": score, "status": "submitted",
                })
            except Exception as ex: print(f"Ошибка сохранения: {ex}")

            self.score_text.value = f"Оценка: {score}/100"
            self.score_text.color = ft.colors.GREEN if score >= 70 else ft.colors.ORANGE if score >= 50 else ft.colors.RED
            self.feedback_text.value = result.get('ai_feedback', 'Нет отзыва')
            self.errors_list.controls = [ft.Text(f"• {err}", size=13) for err in result.get('errors_found', [])] or [ft.Text("Ошибок не найдено! 🎉", color=ft.colors.GREEN)]
            self.tasks_list.controls = [ft.Text(f"{i+1}. {task}", size=13) for i, task in enumerate(result.get('extra_tasks', []))] or [ft.Text("Доп. заданий не требуется.")]
            self.result_card.visible = True
        except Exception as ex: self.page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {str(ex)}")))
        self.loading.visible = False; self.page.update()
