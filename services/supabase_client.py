"""Единый сервис доступа к Supabase."""
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY

class SupabaseService:
    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise RuntimeError("SUPABASE_URL и SUPABASE_KEY обязательны.")
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY) if SUPABASE_SERVICE_KEY else None

    def sign_in(self, email, password):
        return self.client.auth.sign_in_with_password({"email": email.strip(), "password": password})
    def sign_out(self):
        return self.client.auth.sign_out()
    def get_profile(self, user_id):
        return self.client.table("profiles").select("*").eq("id", user_id).single().execute()

    def get_profiles_by_role(self, role):
        return self.client.table("profiles").select("*").eq("role", role).order("full_name").execute()
    def get_profiles_by_class(self, class_name):
        return self.client.table("profiles").select("*").eq("class_name", class_name).order("full_name").execute()
    def get_children(self, parent_id):
        return self.client.table("profiles").select("*").eq("parent_id", parent_id).order("full_name").execute()
    def update_profile(self, user_id, data):
        return self.client.table("profiles").update(data).eq("id", user_id).execute()

    def get_subjects(self):
        return self.client.table("subjects").select("*").order("name").execute()
    def get_subject(self, subject_id):
        return self.client.table("subjects").select("*").eq("id", subject_id).single().execute()

    def get_timetable(self, class_name, day_of_week=None):
        q = self.client.table("timetable").select("*, subjects(name)").eq("class_name", class_name)
        if day_of_week is not None: q = q.eq("day_of_week", day_of_week)
        return q.order("day_of_week").order("lesson_number").execute()

    def get_homeworks(self, class_name=None, subject_id=None, teacher_id=None):
        q = self.client.table("homeworks").select("*, subjects(name), profiles(full_name)")
        if class_name: q = q.eq("class_name", class_name)
        if subject_id: q = q.eq("subject_id", subject_id)
        if teacher_id: q = q.eq("teacher_id", teacher_id)
        return q.order("due_date").execute()
    def get_homework(self, homework_id):
        return self.client.table("homeworks").select("*, subjects(name)").eq("id", homework_id).single().execute()
    def create_homework(self, data):
        return self.client.table("homeworks").insert(data).execute()
    def update_homework(self, homework_id, data):
        return self.client.table("homeworks").update(data).eq("id", homework_id).execute()

    def get_submissions(self, homework_id=None, student_id=None, status=None):
        q = self.client.table("submissions").select("*, profiles(full_name), homeworks(topic, paragraph, exercise, due_date)")
        if homework_id: q = q.eq("homework_id", homework_id)
        if student_id: q = q.eq("student_id", student_id)
        if status: q = q.eq("status", status)
        return q.order("submitted_at", desc=True).execute()
    def submit_homework(self, data):
        return self.client.table("submissions").insert(data).execute()
    def update_submission(self, submission_id, data):
        return self.client.table("submissions").update(data).eq("id", submission_id).execute()

    def get_marks(self, student_id=None, class_name=None, subject_id=None, category=None):
        q = self.client.table("marks").select("""
            id, value, category, comment, created_at, class_name, student_id, subject_id, teacher_id,
            subjects(name),
            student:profiles!marks_student_id_fkey(full_name),
            teacher:profiles!marks_teacher_id_fkey(full_name)
        """)
        if student_id: q = q.eq("student_id", student_id)
        if class_name: q = q.eq("class_name", class_name)
        if subject_id: q = q.eq("subject_id", subject_id)
        if category: q = q.eq("category", category)
        return q.order("created_at", desc=True).execute()
    def add_mark(self, data):
        return self.client.table("marks").insert(data).execute()

    def get_notifications(self, parent_id):
        return self.client.table("notifications").select("*").eq("parent_id", parent_id).order("created_at", desc=True).execute()
    def add_notification(self, data):
        return self.client.table("notifications").insert(data).execute()
    def mark_notification_read(self, notification_id):
        return self.client.table("notifications").update({"is_read": True}).eq("id", notification_id).execute()

    def get_student_total_xp(self, student_id):
        return self.client.table("xp_log").select("xp_amount").eq("student_id", student_id).execute()
    def add_xp(self, data):
        return self.client.table("xp_log").insert(data).execute()

    def upload_file(self, bucket, path, file_data, content_type="image/jpeg"):
        return self.client.storage.from_(bucket).upload(path, file_data, {"content-type": content_type, "upsert": "true"})
    def get_public_url(self, bucket, path):
        return self.client.storage.from_(bucket).get_public_url(path)

    def admin_create_user(self, email, password, user_metadata):
        if not self.admin_client: raise RuntimeError("SUPABASE_SERVICE_KEY не настроен.")
        return self.admin_client.auth.admin.create_user({
            "email": email.strip(), "password": password, "email_confirm": True, "user_metadata": user_metadata
        })
    def admin_update_profile(self, user_id, data):
        if not self.admin_client: raise RuntimeError("SUPABASE_SERVICE_KEY не настроен.")
        return self.admin_client.table("profiles").update(data).eq("id", user_id).execute()
    def admin_list_profiles(self):
        if not self.admin_client: raise RuntimeError("SUPABASE_SERVICE_KEY не настроен.")
        return self.admin_client.table("profiles").select("*").order("full_name").execute()
    def admin_count(self, table):
        if not self.admin_client: raise RuntimeError("SUPABASE_SERVICE_KEY не настроен.")
        return self.admin_client.table(table).select("id", count="exact").limit(1).execute()

supabase = SupabaseService()
