"""Idempotent demo seed script for local development and showcase."""

from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from sqlalchemy import select

from backend.core.security import hash_password, verify_password
from database import SessionLocal, init_db
from models import Course, Enrollment, Lesson, Question, Quiz, User

load_dotenv()


def _get_seed_env(name: str, default: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or value.startswith("replace_with_"):
        return default
    return value


def _get_or_create_user(db, *, full_name: str, email: str, password: str, role: str) -> User:
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        if not verify_password(password, existing.password_hash):
            existing.password_hash = hash_password(password)
        existing.is_active = True
        return existing
    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def _get_or_create_course(
    db,
    *,
    title: str,
    description: str,
    category: str,
    level: str,
    instructor_id: int,
) -> Course:
    existing = db.scalar(select(Course).where(Course.title == title))
    if existing is not None:
        return existing
    course = Course(
        title=title,
        description=description,
        category=category,
        level=level,
        instructor_id=instructor_id,
        status="published",
    )
    db.add(course)
    db.flush()
    return course


def _get_or_create_lesson(
    db,
    *,
    course_id: int,
    position: int,
    title: str,
    content: str,
) -> Lesson:
    existing = db.scalar(
        select(Lesson).where(Lesson.course_id == course_id, Lesson.title == title)
    )
    if existing is not None:
        return existing
    lesson = Lesson(
        course_id=course_id,
        position=position,
        title=title,
        content=content,
        is_published=True,
    )
    db.add(lesson)
    db.flush()
    return lesson


def seed() -> None:
    init_db()
    default_pw = _get_seed_env("SEED_DEFAULT_PASSWORD", "2380")
    with SessionLocal() as db:
        _get_or_create_user(
            db,
            full_name="Sistem Yöneticisi",
            email=_get_seed_env("SEED_ADMIN_EMAIL", "admin@lms.local"),
            password=_get_seed_env("SEED_ADMIN_PASSWORD", default_pw),
            role="admin",
        )
        instructor = _get_or_create_user(
            db,
            full_name="Dr. Ayşe Yılmaz",
            email=_get_seed_env("SEED_INSTRUCTOR_EMAIL", "instructor@lms.local"),
            password=_get_seed_env("SEED_INSTRUCTOR_PASSWORD", default_pw),
            role="instructor",
        )
        student = _get_or_create_user(
            db,
            full_name="Mehmet Kaya",
            email=_get_seed_env("SEED_STUDENT_EMAIL", "student@lms.local"),
            password=_get_seed_env("SEED_STUDENT_PASSWORD", default_pw),
            role="student",
        )

        # Course 1: Python
        py_course = _get_or_create_course(
            db,
            title="Python Programlama Temelleri",
            description=(
                "Sıfırdan Python dilini öğrenin: değişkenler, veri yapıları, döngüler, "
                "fonksiyonlar ve temiz kod pratikleri."
            ),
            category="Programming",
            level="beginner",
            instructor_id=instructor.id,
        )
        l1 = _get_or_create_lesson(
            db,
            course_id=py_course.id,
            position=1,
            title="Değişkenler ve Temel Veri Tipleri",
            content=(
                "### Değişkenler\n"
                "Python'da değişkenler veri saklamak için kullanılır ve tür belirtmek zorunlu değildir.\n\n"
                "Temel veri tipleri:\n"
                "- `int`: Tam sayılar (örn: `42`)\n"
                "- `float`: Ondalıklı sayılar (örn: `3.14`)\n"
                "- `str`: Metinler (örn: `\"Merhaba\"`)\n"
                "- `bool`: Mantıksal değerler (`True`, `False`)"
            ),
        )
        _get_or_create_lesson(
            db,
            course_id=py_course.id,
            position=2,
            title="Listeler ve Sözlükler",
            content=(
                "### Listeler\n"
                "Listeler sıralı ve değiştirilebilir koleksiyonlardır: `sayilar = [1, 2, 3]`.\n\n"
                "### Sözlükler (dict)\n"
                "Anahtar-değer çiftleriyle veri saklanır: `ogrenci = {\"ad\": \"Ali\", \"puan\": 90}`."
            ),
        )
        _get_or_create_lesson(
            db,
            course_id=py_course.id,
            position=3,
            title="Döngüler ve Koşul İfadeleri",
            content=(
                "### Koşullar\n"
                "`if`, `elif`, `else` blokları program akışını yönetir.\n\n"
                "### Döngüler\n"
                "- `for` döngüsü bir koleksiyon üzerinde dolaşmak için kullanılır.\n"
                "- `while` döngüsü belirtilen koşul doğru olduğu sürece çalışır."
            ),
        )

        # Course 2: AI & Prompt Engineering
        ai_course = _get_or_create_course(
            db,
            title="Yapay Zeka ve Prompt Engineering",
            description=(
                "Büyük dil modelleriyle (LLM) etkili iletişim kurma, yapılandırılmış JSON çıktısı "
                "alma ve prompt güvenliği teknikleri."
            ),
            category="AI",
            level="intermediate",
            instructor_id=instructor.id,
        )
        _get_or_create_lesson(
            db,
            course_id=ai_course.id,
            position=1,
            title="Büyük Dil Modellerine (LLM) Giriş",
            content=(
                "LLM'ler metin verisi üzerinde eğitilmiş, bağlama göre yeni metin üretebilen "
                "derin öğrenme modelleridir. Token kavramı hem maliyet hem de bağlam penceresi "
                "açısından kritik öneme sahiptir."
            ),
        )
        _get_or_create_lesson(
            db,
            course_id=ai_course.id,
            position=2,
            title="Etkili Prompt Tasarım İlkeleri",
            content=(
                "Net rol tanımı, beklenen çıktı formatı (örneğin JSON), somut örnekler (few-shot) "
                "ve sınır kuralları model yanıtlarının doğruluğunu önemli ölçüde artırır."
            ),
        )
        _get_or_create_lesson(
            db,
            course_id=ai_course.id,
            position=3,
            title="Prompt Injection ve Güvenlik",
            content=(
                "Kullanıcı girdilerini sistem talimatlarından ayırmak, API anahtarlarını "
                "sunucu tarafında tutmak ve model çıktılarını Pydantic ile doğrulamak temel "
                "AI güvenlik adımlarıdır."
            ),
        )

        # Enroll demo student in Python course
        existing_enrollment = db.scalar(
            select(Enrollment).where(
                Enrollment.user_id == student.id,
                Enrollment.course_id == py_course.id,
            )
        )
        if existing_enrollment is None:
            db.add(Enrollment(user_id=student.id, course_id=py_course.id, status="active"))

        # Sample Quiz for Python course
        existing_quiz = db.scalar(
            select(Quiz).where(Quiz.course_id == py_course.id, Quiz.title == "Python Temelleri Quiz 1")
        )
        if existing_quiz is None:
            quiz = Quiz(
                course_id=py_course.id,
                lesson_id=l1.id,
                title="Python Temelleri Quiz 1",
                created_by=instructor.id,
                is_ai_generated=False,
            )
            db.add(quiz)
            db.flush()
            questions = [
                (
                    "Python'da liste hangi sembolle tanımlanır?",
                    ["{}", "[]", "()", "<>"],
                    1,
                    "Listeler köşeli parantez [] ile tanımlanır.",
                ),
                (
                    "Ondalıklı sayıları temsil eden temel veri tipi hangisidir?",
                    ["int", "str", "float", "bool"],
                    2,
                    "Ondalıklı sayılar float veri tipi ile saklanır.",
                ),
                (
                    "Koşul doğru olduğu sürece çalışan döngü hangisidir?",
                    ["for", "while", "if", "def"],
                    1,
                    "while döngüsü koşul True kaldıkça tekrar eder.",
                ),
                (
                    "Anahtar-değer çiftlerini saklamak için hangi yapı kullanılır?",
                    ["tuple", "set", "dict", "int"],
                    2,
                    "Sözlükler (dict) anahtar-değer eşleşmeleri tutar.",
                ),
            ]
            for q_text, opts, correct_idx, expl in questions:
                db.add(
                    Question(
                        quiz_id=quiz.id,
                        question_text=q_text,
                        question_type="multiple_choice",
                        options_json=json.dumps(opts, ensure_ascii=False),
                        correct_answer=str(correct_idx),
                        explanation=expl,
                        points=1,
                    )
                )

        db.commit()
    print("Demo seed data ensured successfully (idempotent).")


if __name__ == "__main__":
    seed()
