"""Sprint 1 JSON API views for Login, Registration, Subjects, and session state."""
import json

from django.contrib.auth import login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import Student, Subject, Teacher, TeacherSubject, User
from .services import APPROVAL_REJECTED, get_user_approval_status


def _parse_json(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _serialize_user(user, request=None):
    avatar_url = None
    if user.avatar:
        avatar_url = (
            request.build_absolute_uri(user.avatar.url)
            if request is not None
            else user.avatar.url
        )

    data = {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": user.role,
        "is_active": user.is_active,
        "is_staff": user.is_staff,
        "avatar_url": avatar_url,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }

    if hasattr(user, "student_profile"):
        student = user.student_profile
        data["student"] = {
            "grade": student.grade,
            "classLetter": student.classLetter,
        }
    if hasattr(user, "teacher_profile"):
        teacher = user.teacher_profile
        data["teacher"] = {
            "subjects": [
                {"id": s.id, "name": s.name, "slug": s.slug}
                for s in teacher.subjects.order_by("id")
            ]
        }
    if hasattr(user, "admin_profile"):
        admin_profile = user.admin_profile
        data["admin"] = {
            "school_name": admin_profile.school_name,
            "position": admin_profile.position,
        }
    return data


def _validate_common_registration(payload, role):
    errors = {}
    first_name = str(payload.get("first_name", "")).strip()
    last_name = str(payload.get("last_name", "")).strip()
    patronymic = str(payload.get("patronymic", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))

    if not first_name:
        errors["first_name"] = "Вкажіть ім’я."
    if not last_name:
        errors["last_name"] = "Вкажіть прізвище."
    if not email:
        errors["email"] = "Вкажіть електронну пошту."
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors["email"] = "Вкажіть коректну електронну пошту."

    full_name = " ".join(part for part in (last_name, first_name, patronymic) if part)

    if not password:
        errors["password"] = "Вкажіть пароль."
    else:
        candidate = User(
            email=email if "email" not in errors else "",
            first_name=first_name,
            last_name=last_name,
            full_name=full_name,
            role=role,
        )
        try:
            validate_password(password, user=candidate)
        except ValidationError as exc:
            errors["password"] = " ".join(exc.messages)

    return {
        "first_name": first_name,
        "last_name": last_name,
        "full_name": full_name,
        "email": email,
        "password": password,
    }, errors


@require_GET
@ensure_csrf_cookie
def csrf_view(request):
    return JsonResponse({"csrfToken": get_token(request)})


@require_GET
def subjects_view(request):
    subjects = list(Subject.objects.order_by("id").values("id", "name", "slug"))
    return JsonResponse({"subjects": subjects})


@require_POST
def register_student_view(request):
    payload = _parse_json(request)
    if payload is None:
        return JsonResponse({"detail": "Некоректний формат JSON."}, status=400)

    cleaned, errors = _validate_common_registration(payload, User.Role.STUDENT)

    raw_grade = payload.get("grade")
    grade = None
    try:
        grade = int(str(raw_grade).strip())
        if not 1 <= grade <= 11:
            raise ValueError
    except (TypeError, ValueError):
        errors["grade"] = "Клас має бути числом від 1 до 11."

    class_letter = str(payload.get("classLetter", "")).strip().upper()
    if not class_letter:
        errors["classLetter"] = "Вкажіть літеру класу."
    elif len(class_letter) > 10:
        errors["classLetter"] = "Літера класу занадто довга."

    if errors:
        return JsonResponse(
            {"detail": "Перевірте правильність заповнених полів.", "errors": errors},
            status=400,
        )

    if User.objects.filter(email=cleaned["email"]).exists():
        return JsonResponse(
            {
                "detail": "Користувач з такою електронною поштою вже існує.",
                "errors": {"email": "Ця електронна пошта вже зареєстрована."},
            },
            status=409,
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                email=cleaned["email"],
                password=cleaned["password"],
                first_name=cleaned["first_name"],
                last_name=cleaned["last_name"],
                full_name=cleaned["full_name"],
                role=User.Role.STUDENT,
                is_active=False,  # Pending school admin approval
            )
            Student.objects.create(
                user=user,
                grade=grade,
                classLetter=class_letter,
            )
    except IntegrityError:
        return JsonResponse(
            {
                "detail": "Користувач з такою електронною поштою вже існує.",
                "errors": {"email": "Ця електронна пошта вже зареєстрована."},
            },
            status=409,
        )

    return JsonResponse(
        {
            "status": "pending_approval",
            "detail": "Ми передали вашу заявку на реєстрацію адміністрації школи.",
            "user": _serialize_user(user, request),
        },
        status=201,
    )


@require_POST
def register_teacher_view(request):
    payload = _parse_json(request)
    if payload is None:
        return JsonResponse({"detail": "Некоректний формат JSON."}, status=400)

    cleaned, errors = _validate_common_registration(payload, User.Role.TEACHER)

    raw_subject_ids = payload.get("subject_ids")
    subjects = []
    if not isinstance(raw_subject_ids, list) or not raw_subject_ids:
        errors["subject_ids"] = "Оберіть принаймні один предмет."
    else:
        try:
            subject_ids = sorted({int(item) for item in raw_subject_ids})
        except (TypeError, ValueError):
            errors["subject_ids"] = "Некоректний список предметів."
        else:
            subjects = list(Subject.objects.filter(id__in=subject_ids))
            if len(subjects) != len(subject_ids):
                errors["subject_ids"] = "Один або кілька обраних предметів не знайдено."

    if errors:
        return JsonResponse(
            {"detail": "Перевірте правильність заповнених полів.", "errors": errors},
            status=400,
        )

    if User.objects.filter(email=cleaned["email"]).exists():
        return JsonResponse(
            {
                "detail": "Користувач з такою електронною поштою вже існує.",
                "errors": {"email": "Ця електронна пошта вже зареєстрована."},
            },
            status=409,
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                email=cleaned["email"],
                password=cleaned["password"],
                first_name=cleaned["first_name"],
                last_name=cleaned["last_name"],
                full_name=cleaned["full_name"],
                role=User.Role.TEACHER,
                is_active=False,  # Pending school admin approval
            )
            teacher = Teacher.objects.create(user=user)
            TeacherSubject.objects.bulk_create(
                [TeacherSubject(teacher=teacher, subject=subject) for subject in subjects]
            )
    except IntegrityError:
        return JsonResponse(
            {
                "detail": "Користувач з такою електронною поштою вже існує.",
                "errors": {"email": "Ця електронна пошта вже зареєстрована."},
            },
            status=409,
        )

    return JsonResponse(
        {
            "status": "pending_approval",
            "detail": "Ми передали вашу заявку на реєстрацію адміністрації школи.",
            "user": _serialize_user(user, request),
        },
        status=201,
    )


@require_POST
def login_view(request):
    payload = _parse_json(request)
    if payload is None:
        return JsonResponse({"detail": "Некоректний формат JSON."}, status=400)

    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    if not email or not password:
        return JsonResponse(
            {
                "code": "missing_credentials",
                "detail": "Введіть електронну пошту та пароль.",
            },
            status=400,
        )

    user = User.objects.filter(email=email).first()
    if user is None or not user.check_password(password):
        return JsonResponse(
            {
                "code": "invalid_credentials",
                "detail": "Невірна електронна пошта або пароль.",
            },
            status=401,
        )

    if not user.is_active:
        approval_status = get_user_approval_status(user)
        if approval_status == APPROVAL_REJECTED:
            return JsonResponse(
                {
                    "code": "account_rejected",
                    "approval_status": approval_status,
                    "detail": (
                        "Вашу заявку відхилено адміністрацією школи. "
                        "Зверніться до адміністрації для уточнення деталей."
                    ),
                },
                status=403,
            )
        return JsonResponse(
            {
                "code": "pending_approval",
                "approval_status": approval_status,
                "detail": (
                    "Вашу заявку передано на розгляд адміністрації школи. "
                    "Очікуйте підтвердження перед входом."
                ),
            },
            status=403,
        )

    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"user": _serialize_user(user, request)})


@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"detail": "Ви вийшли з облікового запису."})


@require_GET
def me_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"code": "unauthenticated", "detail": "Необхідна авторизація."},
            status=401,
        )
    return JsonResponse({"user": _serialize_user(request.user, request)})
