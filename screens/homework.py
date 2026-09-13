"""Работа с домашними заданиями: учитель создаёт, ученик просматривает."""
import flet as ft
from datetime import datetime, timedelta, timezone
from models.user import app_state
from services.supabase_client import supabase

class HomeworkScreen(ft.View):
    def __init__(self,page,on_navigate):
        super().__init__(route="/homework")
        self.page=page; self.on_navigate=on_navigate; self.user=app_state.current_user
        self.build_ui()

    def build_ui(self):
        if self.user.role=="teacher": self.build_teacher()
        else: self.build_student()

    def build_student(self):
        items=ft.Column(spacing=10)
        try:
            res=supabase.get_homeworks(class_name=self.user.class_name)
            for hw in (res.data or []):
                subject=hw.get("subjects",{}).get("name","Предмет")
                title=hw.get("topic") or hw.get("paragraph") or "Домашнее задание"
                exercise=hw.get("exercise") or ""
                due=hw.get("due_date") or "без дедлайна"
                items.controls.append(ft.Card(content=ft.Container(content=ft.Column([
                    ft.Text(f"{subject}: {title}",size=17,weight=ft.FontWeight.BOLD),
                    ft.Text(exercise) if exercise else ft.Container(),
                    ft.Text(f"Дедлайн: {due}",size=12,color=ft.colors.ON_SURFACE_VARIANT)
                ],spacing=6),padding=14)))
            if not items.controls: items.controls.append(ft.Text("Домашних заданий пока нет."))
        except Exception as ex: items.controls.append(ft.Text(f"Ошибка: {ex}",color=ft.colors.RED))
        self.controls=[ft.AppBar(title=ft.Text("Домашние задания")),
            ft.Container(content=ft.Column([items,ft.ElevatedButton("Проверить выполненное по фото",icon=ft.icons.CAMERA_ALT,on_click=lambda e:self.on_navigate("ai_homework"))],scroll=ft.ScrollMode.AUTO,spacing=15),padding=15,expand=True)]

    def build_teacher(self):
        self.subject=ft.Dropdown(label="Предмет",width=360)
        self.topic=ft.TextField(label="Тема / название",width=360)
        self.paragraph=ft.TextField(label="Параграф (необязательно)",width=360)
        self.exercise=ft.TextField(label="Упражнение / задание",multiline=True,min_lines=2,max_lines=5,width=360)
        self.due=ft.TextField(label="Дедлайн YYYY-MM-DD HH:MM",width=360)
        self.message=ft.Text("")
        try:
            res=supabase.get_subjects()
            self.subject.options=[ft.dropdown.Option(s["id"],s["name"]) for s in (res.data or [])]
            if self.user.subject_id: self.subject.value=self.user.subject_id
        except Exception as ex: self.message.value=f"Не удалось загрузить предметы: {ex}"
        form=ft.Column([ft.Text("Новое домашнее задание",size=20,weight=ft.FontWeight.BOLD),self.subject,self.topic,self.paragraph,self.exercise,self.due,
            ft.ElevatedButton("Опубликовать",icon=ft.icons.SEND,on_click=self.create),self.message],horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=10)
        self.controls=[ft.AppBar(title=ft.Text("Домашние задания")),
            ft.Container(content=ft.Column([form,ft.Divider(),ft.Text("Мои задания",size=18,weight=ft.FontWeight.BOLD),self._teacher_list()],scroll=ft.ScrollMode.AUTO,spacing=15),padding=15,expand=True)]

    def _teacher_list(self):
        col=ft.Column(spacing=6)
        try:
            res=supabase.get_homeworks(class_name=self.user.class_name,teacher_id=self.user.user_id)
            for h in (res.data or [])[:20]:
                col.controls.append(ft.ListTile(title=ft.Text(h.get("topic") or "Без названия"),subtitle=ft.Text(h.get("due_date") or "без дедлайна")))
            if not col.controls: col.controls.append(ft.Text("Вы ещё не публиковали задания."))
        except Exception as ex: col.controls.append(ft.Text(f"Ошибка: {ex}"))
        return col

    def create(self,e):
        if not self.subject.value or not self.exercise.value.strip():
            self.message.value="Выберите предмет и укажите задание."; self.page.update(); return
        try:
            due=self.due.value.strip()
            if not due:
                due_dt=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
            else:
                due_dt=datetime.fromisoformat(due).replace(tzinfo=timezone.utc).isoformat()
            supabase.create_homework({"class_name":self.user.class_name,"subject_id":self.subject.value,
                "teacher_id":self.user.user_id,"topic":self.topic.value.strip() or "Домашнее задание",
                "paragraph":self.paragraph.value.strip() or None,"exercise":self.exercise.value.strip(),
                "note":None,"due_date":due_dt})
            self.message.value="Задание опубликовано ✅"; self.topic.value=""; self.exercise.value=""; self.paragraph.value=""
            self.page.update()
        except Exception as ex: self.message.value=f"Ошибка публикации: {ex}"; self.page.update()
