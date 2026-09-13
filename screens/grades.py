"""Электронный журнал на базе таблицы marks."""
import flet as ft
from collections import defaultdict
from models.user import app_state
from services.supabase_client import supabase

class GradesScreen(ft.View):
    def __init__(self,page,on_navigate):
        super().__init__(route="/grades"); self.page=page; self.on_navigate=on_navigate; self.user=app_state.current_user; self.build_ui()

    def build_ui(self):
        if self.user.role=="teacher": self.build_teacher_view()
        elif self.user.role=="parent": self.build_parent_view()
        else: self.build_student_view()

    def build_student_view(self):
        self.grades_list=ft.Column(spacing=8)
        try:
            marks=supabase.get_marks(student_id=self.user.user_id).data or []
            by_subject=defaultdict(list)
            for m in marks:
                try: by_subject[(m.get("subjects") or {}).get("name","Неизвестно")].append(float(m.get("value")))
                except (TypeError,ValueError): pass
            for subject,vals in by_subject.items():
                avg=sum(vals)/len(vals)
                self.grades_list.controls.append(ft.Card(content=ft.Container(content=ft.Column([
                    ft.Row([ft.Text(subject,weight=ft.FontWeight.BOLD,expand=True),ft.Text(f"{avg:.2f}",color=ft.colors.PRIMARY,weight=ft.FontWeight.BOLD)]),
                    ft.Text("Оценки: "+"  ".join(str(int(v)) if v.is_integer() else str(v) for v in vals))
                ]),padding=14)))
            if not self.grades_list.controls: self.grades_list.controls.append(ft.Text("Пока нет оценок."))
        except Exception as ex: self.grades_list.controls.append(ft.Text(f"Ошибка: {ex}",color=ft.colors.RED))
        self.target=ft.Slider(min=2,max=5,divisions=6,value=4.5,label="{value}")
        self.future=ft.Dropdown(label="Будущих оценок",value="3",options=[ft.dropdown.Option(str(x)) for x in range(1,11)],width=180)
        self.forecast=ft.Text("")
        card=ft.Card(content=ft.Container(content=ft.Column([
            ft.Text("🎯 Цель на ближайшие оценки",size=16,weight=ft.FontWeight.BOLD),self.target,self.future,
            ft.ElevatedButton("Рассчитать",icon=ft.icons.CALCULATE,on_click=self.calculate_target),self.forecast
        ]),padding=14))
        self.controls=[ft.AppBar(title=ft.Text("Мои оценки")),
            ft.Container(content=ft.Column([card,self.grades_list],scroll=ft.ScrollMode.AUTO,spacing=12),padding=15,expand=True)]

    def calculate_target(self,e):
        try:
            marks=supabase.get_marks(student_id=self.user.user_id).data or []
            vals=[float(m["value"]) for m in marks if m.get("value") is not None]
            target=float(self.target.value); k=int(self.future.value); n=len(vals)
            if not vals: self.forecast.value="Нет текущих оценок — ориентируйтесь на цель."; return
            needed=(target*(n+k)-sum(vals))/k
            if needed<=2: msg=f"Для цели {target:.1f} достаточно в среднем {max(2,needed):.2f} за следующие {k} оценок."
            elif needed>5: msg=f"Цель {target:.1f} за {k} оценок математически недостижима без пересмотра старых оценок."
            else: msg=f"Нужно в среднем {needed:.2f} за следующие {k} оценок."
            self.forecast.value=msg; self.page.update()
        except Exception as ex: self.forecast.value=f"Ошибка: {ex}"; self.page.update()

    def build_teacher_view(self):
        self.category=ft.Dropdown(label="Категория",value="homework",options=[
            ft.dropdown.Option("homework","Домашнее"),ft.dropdown.Option("classwork","Классная"),
            ft.dropdown.Option("quarterly","Четвертная"),ft.dropdown.Option("annual","Годовая"),ft.dropdown.Option("behavior","Поведение")
        ],width=220,on_change=lambda e:self.load_teacher_marks())
        self.table=ft.DataTable(columns=[ft.DataColumn(ft.Text("Ученик")),ft.DataColumn(ft.Text("Оценка")),ft.DataColumn(ft.Text("Комментарий"))],rows=[])
        self.controls=[ft.AppBar(title=ft.Text("Журнал")),
            ft.Container(content=ft.Column([self.category,ft.ElevatedButton("Добавить оценку",icon=ft.icons.ADD,on_click=self.add_mark_dialog),self.table],scroll=ft.ScrollMode.AUTO,spacing=10),padding=15,expand=True)]
        self.load_teacher_marks()

    def load_teacher_marks(self):
        try:
            marks=supabase.get_marks(class_name=self.user.class_name,subject_id=self.user.subject_id,category=self.category.value).data or []
            self.table.rows=[]
            for m in marks:
                name=(m.get("student") or {}).get("full_name","Ученик")
                self.table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(name)),ft.DataCell(ft.Text(str(m.get("value","")))),ft.DataCell(ft.Text(m.get("comment") or "—"))]))
            self.page.update()
        except Exception as ex: self.page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка загрузки: {ex}")))

    def add_mark_dialog(self,e):
        try: students=supabase.get_profiles_by_class(self.user.class_name or "").data or []
        except Exception: students=[]
        student=ft.Dropdown(label="Ученик",options=[ft.dropdown.Option(s["id"],s.get("full_name","")) for s in students if s.get("role")=="student"],width=320)
        value=ft.TextField(label="Оценка 2–5",width=150)
        comment=ft.TextField(label="Комментарий",multiline=True)
        def close(e): dlg.open=False; self.page.update()
        def save(e):
            try:
                v=float(value.value)
                if not student.value or not 2<=v<=5: raise ValueError("Выберите ученика и введите оценку от 2 до 5.")
                supabase.add_mark({"student_id":student.value,"subject_id":self.user.subject_id,"value":v,"category":self.category.value,
                    "comment":comment.value.strip() or None,"teacher_id":self.user.user_id,"class_name":self.user.class_name})
                close(e); self.load_teacher_marks()
            except Exception as ex: self.page.show_snack_bar(ft.SnackBar(ft.Text(str(ex))))
        dlg=ft.AlertDialog(title=ft.Text("Новая оценка"),content=ft.Column([student,value,comment],tight=True),actions=[ft.TextButton("Отмена",on_click=close),ft.ElevatedButton("Сохранить",on_click=save)])
        self.page.dialog=dlg; dlg.open=True; self.page.update()

    def build_parent_view(self):
        content=ft.Column(spacing=10)
        try:
            children=supabase.get_children(self.user.user_id).data or []
            for child in children:
                marks=supabase.get_marks(student_id=child["id"]).data or []
                by=defaultdict(list)
                for m in marks:
                    try: by[(m.get("subjects") or {}).get("name","Предмет")].append(float(m.get("value")))
                    except: pass
                rows=[ft.Text(child.get("full_name","Ребёнок"),size=17,weight=ft.FontWeight.BOLD)]
                rows += [ft.Text(f"{s}: {sum(v)/len(v):.2f}") for s,v in by.items()]
                content.controls.append(ft.Card(content=ft.Container(content=ft.Column(rows),padding=14)))
            if not children: content.controls.append(ft.Text("Нет привязанных детей."))
        except Exception as ex: content.controls.append(ft.Text(f"Ошибка: {ex}",color=ft.colors.RED))
        self.controls=[ft.AppBar(title=ft.Text("Успеваемость")),
            ft.Container(content=content,padding=15,expand=True)]
