"""Gemini AI — google-genai (новый SDK)"""
import json
from google import genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from PIL import Image
import io

class GeminiService:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = GEMINI_MODEL

    def check_homework(self, image_bytes: bytes, subject: str, task_description: str) -> dict:
        image = Image.open(io.BytesIO(image_bytes))
        prompt = f"""Ты — строгий, но мотивирующий учитель по предмету {subject}.
Проанализируй фото выполненного домашнего задания.
Задание: {task_description}

Твоя задача:
1. Распознай текст/решение на фото (OCR)
2. Проверь правильность
3. Найди ошибки
4. Дай саркастично-мотивирующий отзыв
5. Предложи микро-задания на отработку пробелов

Верни СТРОГО JSON без markdown:
{{
  "score": число от 0 до 100,
  "ai_feedback": "персонализированный отзыв",
  "extra_tasks": ["задание 1", "задание 2", "задание 3"],
  "errors_found": ["ошибка 1", "ошибка 2"]
}}
"""
        response = self.client.models.generate_content(model=self.model, contents=[prompt, image])
        text = response.text
        try:
            if "```json" in text: text = text.split("```json")[1].split("```")[0]
            elif "```" in text: text = text.split("```")[1].split("```")[0]
            return json.loads(text.strip())
        except Exception:
            return {"score": 0, "ai_feedback": "Не удалось распознать ответ ИИ.", "extra_tasks": [], "errors_found": []}

    def tutor_explain(self, topic: str, context: str = "", level: str = "средний") -> str:
        prompt = f"""Ты — дружелюбный репетитор. Объясни тему простыми словами, используя аналогии.
Тема: {topic}
Контекст урока: {context}
Уровень ученика: {level}
Дай краткое объяснение (макс 500 слов). Используй эмодзи.
"""
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        return response.text

    def generate_test(self, topic: str, subject: str, count: int = 15) -> list:
        prompt = f"""Сгенерируй {count} тестовых вопросов по теме "{topic}" (предмет: {subject}).
Формат: JSON объект {{"question": "...", "options": ["A","B","C","D"], "correct_index": 0, "explanation": "..."}}
Верни СТРОГО JSON массив без markdown.
"""
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        text = response.text
        try:
            if "```json" in text: text = text.split("```json")[1].split("```")[0]
            elif "```" in text: text = text.split("```")[1].split("```")[0]
            return json.loads(text.strip())
        except Exception: return []

    def predict_target_grade(self, current_grades: list, target: float) -> dict:
        avg = sum(current_grades) / len(current_grades) if current_grades else 0
        prompt = f"""Ученик имеет оценки: {current_grades}. Целевая: {target}. Текущая: {avg:.2f}.
Рассчитай прогноз. Верни JSON: {{"current_avg": число, "target": число, "needed_avg": число, "recommendations": ["..."], "progress_percent": число}}
"""
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        text = response.text
        try:
            if "```json" in text: text = text.split("```json")[1].split("```")[0]
            elif "```" in text: text = text.split("```")[1].split("```")[0]
            return json.loads(text.strip())
        except Exception:
            return {"current_avg": avg, "target": target, "needed_avg": target, "recommendations": ["Продолжай работать!"], "progress_percent": 50}

gemini = GeminiService()
