"""Клиент Supabase — 1:1 под твою реальную схему"""
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY

class SupabaseService:
    def __init__(self):
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.admin_client: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

    # ========== AUTH ==========
    def sign_in(self, email: str, password: str):
        return self.client.auth.sign_in_with_password({"email": email, "password": password})

    def sign_out(self):
        return self.client.auth.sign_out()

    def get_user(self):
        return self.client.auth.get_user()

    # ========== PROFILES ==========
    def get_profile(self, user_id: str):
        return self.client.table("profiles").select("*").eq("id", user_id).single().execute()

    def get_profiles_by_role(self, role: str):
        return self.client.table("profiles").select("*").eq("role", role).execute()

    def get_profiles_by_class(self, class_name: str):
        return self.client.table("profiles").select("*").eq("class_name", class_name).execute()

    def get_children(self, parent_id: str):
        """Получить детей родителя по parent_id"""
        return self.client.table("profiles").select("*").eq("parent_id", parent_id).execute()

    def update_profile(self, user_id: str, data: dict):
        return self.client.table("profiles").update(data).eq("id", user_id).execute()

    # ========== SUBJECTS ==========
    def get_subjects(self):
        return self.client.table("subjects").select("*").execute()

    def get_subject(self, subject_id: str):
        return self.client.table("subjects").select("*").eq("id", subject_id).single().execute()

    # ========== TIMETABLE ==========
    def get_timetable(self, class_name: str, day_of_week: int = None):
        q = self.client.table("timetable").select("*, subjects(name)").eq("class_name", class_name)
        if day_of_week is not None:
            q = q.eq("day_of_week", day_of_week)
        return q.order("lesson_number").execute()

    # ========== HOMEWORKS ==========
    def get_homeworks(self, class_name: str = None, subject_id: str = None):
        q = self.client.table("homeworks").select("*, subjects(name), profiles(full_name)")
        if class_name:
            q = q.eq("class_name", class_name)
        if subject_id:
            q = q.eq("subject_id", subject_id)
        return q.order("due_date", desc=False).execute()

    def get_homework(self, homework_id: str):
        return self.client.table("homeworks").select("*, subjects(name)").eq("id", homework_id).single().execute()

    def create_homework(self, data: dict):
        return self.client.table("homeworks").insert(data).execute()

    def update_homework(self, homework_id: str, data: dict):
        return self.client.table("homeworks").update(data).eq("id", homework_id).execute()

    # ========== SUBMISSIONS ==========
    def get_submissions(self, homework_id: str = None, student_id: str = None):
        q = self.client.table("submissions").select("*, profiles(full_name), homeworks(topic, due_date)")
        if homework_id:
            q = q.eq("homework_id", homework_id)
        if student_id:
            q = q.eq("student_id", student_id)
        return q.order("submitted_at", desc=True).execute()

    def submit_homework(self, data: dict):
        return self.client.table("submissions").insert(data).execute()

    def update_submission(self, submission_id: str, data: dict):
        return self.client.table("submissions").update(data).eq("id", submission_id).execute()

    # ========== MARKS (твоя таблица!) ==========
    def get_marks(self, student_id: str = None, class_name: str = None, subject_id: str = None, category: str = None):
        q = self.client.table("marks").select("""
            id, value, category, comment, created_at, class_name,
            subjects(name),
            student:profiles!marks_student_id_fkey(full_name),
            teacher:profiles!marks_teacher_id_fkey(full_name)
        """)
        if student_id: q = q.eq("student_id", student_id)
        if class_name: q = q.eq("class_name", class_name)
        if subject_id: q = q.eq("subject_id", subject_id)
        if category: q = q.eq("category", category)
        return q.order("created_at", desc=True).execute()

    def add_mark(self, data: dict):
        return self.client.table("marks").insert(data).execute()

    def get_student_average(self, student_id: str, subject_id: str = None):
        """Получить среднюю оценку ученика"""
        q = self.client.table("marks").select("value").eq("student_id", student_id)
        if subject_id:
            q = q.eq("subject_id", subject_id)
        return q.execute()

    # ========== LESSON MATERIALS ==========
    def get_lesson_materials(self, subject_id: str = None, teacher_id: str = None):
        q = self.client.table("lesson_materials").select("*, subjects(name), profiles(full_name)")
        if subject_id:
            q = q.eq("subject_id", subject_id)
        if teacher_id:
            q = q.eq("teacher_id", teacher_id)
        return q.execute()

    def add_lesson_material(self, data: dict):
        return self.client.table("lesson_materials").insert(data).execute()

    # ========== NOTIFICATIONS ==========
    def get_notifications(self, parent_id: str):
        return self.client.table("notifications").select("*").eq("parent_id", parent_id).order("created_at", desc=True).execute()

    def add_notification(self, data: dict):
        return self.client.table("notifications").insert(data).execute()

    def mark_notification_read(self, notification_id: str):
        return self.client.table("notifications").update({"is_read": True}).eq("id", notification_id).execute()

    # ========== XP / LEADERBOARD ==========
    def get_xp(self, student_id: str = None):
        q = self.client.table("xp_log").select("*")
        if student_id:
            q = q.eq("student_id", student_id)
        return q.execute()

    def add_xp(self, data: dict):
        return self.client.table("xp_log").insert(data).execute()

    def get_student_total_xp(self, student_id: str):
        """Получить суммарный XP ученика"""
        return self.client.table("xp_log").select("xp_amount").eq("student_id", student_id).execute()

    # ========== STORAGE ==========
    def upload_file(self, bucket: str, path: str, file_data: bytes):
        return self.client.storage.from_(bucket).upload(path, file_data)

    def get_public_url(self, bucket: str, path: str):
        return self.client.storage.from_(bucket).get_public_url(path)

    # ========== ADMIN ==========
    def admin_create_user(self, email: str, password: str, user_metadata: dict):
        return self.admin_client.auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True,
            "user_metadata": user_metadata
        })

supabase = SupabaseService()