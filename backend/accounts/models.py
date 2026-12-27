"""Sprint 1 models strictly aligned with assets/database/database.xml."""
import uuid

from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class UserManager(BaseUserManager):
    """Email-based user manager matching User(AbstractUser) without username."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Електронна пошта є обов’язковою.")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", True)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("full_name", "Адміністратор школи")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom user model mapping draw.io User(AbstractUser)."""

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Учень"
        TEACHER = "TEACHER", "Вчитель"
        ADMIN = "ADMIN", "Адміністратор"

    username = None

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("Електронна пошта", unique=True)
    full_name = models.CharField("ПІБ", max_length=255)
    role = models.CharField(
        "Роль",
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    avatar = models.ImageField(
        "Аватар",
        upload_to="avatars/",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "Користувач"
        verbose_name_plural = "Користувачі"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name or self.email} ({self.get_role_display()})"


class Subject(models.Model):
    """School subject referenced by Teacher.subjects."""

    id = models.AutoField(primary_key=True)
    name = models.CharField("Назва", max_length=150, unique=True)
    slug = models.SlugField("Slug", max_length=150, unique=True)

    class Meta:
        verbose_name = "Предмет"
        verbose_name_plural = "Предмети"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Student(models.Model):
    """Student profile mapped 1:1 to User (savedMaterials deferred past Sprint 1)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="student_profile",
        verbose_name="Користувач",
    )
    grade = models.PositiveSmallIntegerField(
        "Клас",
        validators=[MinValueValidator(1), MaxValueValidator(11)],
    )
    classLetter = models.CharField("Літера класу", max_length=10)

    class Meta:
        verbose_name = "Учень"
        verbose_name_plural = "Учні"
        ordering = ["grade", "classLetter", "user__full_name"]

    def __str__(self):
        return f"{self.user.full_name} — {self.grade}-{self.classLetter}"


class Teacher(models.Model):
    """Teacher profile mapped 1:1 to User."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="teacher_profile",
        verbose_name="Користувач",
    )
    subjects = models.ManyToManyField(
        Subject,
        through="TeacherSubject",
        related_name="teachers",
        verbose_name="Предмети",
    )

    class Meta:
        verbose_name = "Вчитель"
        verbose_name_plural = "Вчителі"
        ordering = ["user__full_name"]

    def __str__(self):
        return self.user.full_name


class TeacherSubject(models.Model):
    """Explicit junction table matching draw.io teacher_subject."""

    id = models.AutoField(primary_key=True)
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        verbose_name="Вчитель",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        verbose_name="Предмет",
    )

    class Meta:
        db_table = "teacher_subject"
        verbose_name = "Предмет вчителя"
        verbose_name_plural = "Предмети вчителів"
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "subject"],
                name="unique_teacher_subject",
            )
        ]

    def __str__(self):
        return f"{self.teacher} — {self.subject}"


class Admin(models.Model):
    """School administrator profile mapped 1:1 to User."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="admin_profile",
        verbose_name="Користувач",
    )
    school_name = models.CharField("Назва школи", max_length=255)
    position = models.CharField("Посада", max_length=150)

    class Meta:
        verbose_name = "Адміністратор школи"
        verbose_name_plural = "Адміністратори школи"
        ordering = ["school_name", "user__full_name"]

    def __str__(self):
        return f"{self.user.full_name} — {self.position} ({self.school_name})"
