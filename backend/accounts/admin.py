"""Django Admin configuration for superuser approval and account management."""
from django.contrib import admin, messages
from django.contrib.admin.models import LogEntry
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from .models import Admin, Student, Subject, Teacher, TeacherSubject, User
from .services import (
    APPROVAL_APPROVED,
    APPROVAL_PENDING,
    APPROVAL_REJECTED,
    approve_user_account,
    get_approval_metadata,
    get_rejected_user_ids,
    get_user_approval_status,
    reject_user_account,
)

admin.site.site_header = "Litéra — Адміністрування"
admin.site.site_title = "Litéra Admin"
admin.site.index_title = "Керування обліковими записами, ролями та заявками"


def _status_badge_html(status):
    if status == APPROVAL_APPROVED:
        bg, fg, label = "#e6f4ea", "#137333", "Підтверджено"
    elif status == APPROVAL_REJECTED:
        bg, fg, label = "#fce8e6", "#b42318", "Відхилено"
    else:
        bg, fg, label = "#fef7e0", "#b06000", "Очікує на розгляд"
    return format_html(
        '<span style="display:inline-block;padding:2px 9px;border-radius:999px;'
        'font-size:11px;font-weight:600;background:{};color:{};">{}</span>',
        bg,
        fg,
        label,
    )


def _registration_summary(user):
    if hasattr(user, "student_profile"):
        s = user.student_profile
        return f"{s.grade}-{s.classLetter} клас"
    if hasattr(user, "teacher_profile"):
        names = list(user.teacher_profile.subjects.values_list("name", flat=True))
        return ", ".join(names) or "Предмети не вказано"
    if hasattr(user, "admin_profile"):
        a = user.admin_profile
        return f"{a.position} ({a.school_name})"
    return "—"


def _require_superuser(request):
    if not (request.user.is_active and request.user.is_superuser):
        raise PermissionDenied("Лише суперкористувач може підтверджувати або відхиляти заявки.")


class ApprovalStatusFilter(admin.SimpleListFilter):
    title = "статус заявки"
    parameter_name = "approval_status"
    user_lookup_field = "id"

    def lookups(self, request, model_admin):
        return (
            ("pending", "Очікує на розгляд (Pending)"),
            ("approved", "Підтверджено (Approved)"),
            ("rejected", "Відхилено / Відкликано (Rejected)"),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset

        active_field = "is_active" if self.user_lookup_field == "id" else "user__is_active"
        id_field = "id" if self.user_lookup_field == "id" else "user_id"

        if value == "approved":
            return queryset.filter(**{active_field: True})

        rejected_ids = get_rejected_user_ids()
        if value == "rejected":
            return queryset.filter(**{active_field: False, f"{id_field}__in": rejected_ids})
        if value == "pending":
            return queryset.filter(**{active_field: False}).exclude(**{f"{id_field}__in": rejected_ids})
        return queryset


class ProfileApprovalStatusFilter(ApprovalStatusFilter):
    user_lookup_field = "user_id"


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "full_name", "first_name", "last_name", "role", "is_active")


class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


class StudentInline(admin.StackedInline):
    model = Student
    extra = 0
    max_num = 1
    can_delete = True


class TeacherInline(admin.StackedInline):
    model = Teacher
    extra = 0
    max_num = 1
    can_delete = True


class AdminProfileInline(admin.StackedInline):
    model = Admin
    extra = 0
    max_num = 1
    can_delete = True


class TeacherSubjectInline(admin.TabularInline):
    model = TeacherSubject
    extra = 1
    autocomplete_fields = ("subject",)


@admin.action(description="Підтвердити вибрані заявки (Approve selected users)")
def approve_users_action(modeladmin, request, queryset):
    _require_superuser(request)
    count = 0
    for user in queryset:
        approve_user_account(user, actor=request.user)
        count += 1
    modeladmin.message_user(
        request,
        f"Підтверджено облікових записів: {count}.",
        level=messages.SUCCESS,
    )


@admin.action(description="Відхилити / відкликати доступ (Reject / Revoke approval)")
def reject_users_action(modeladmin, request, queryset):
    _require_superuser(request)
    count = 0
    for user in queryset:
        if user.pk == request.user.pk:
            continue
        reject_user_account(user, actor=request.user)
        count += 1
    modeladmin.message_user(
        request,
        f"Відхилено / деактивовано облікових записів: {count}.",
        level=messages.WARNING,
    )


@admin.action(description="Підтвердити вибрані заявки (Approve selected users)")
def approve_profiles_action(modeladmin, request, queryset):
    _require_superuser(request)
    users = User.objects.filter(pk__in=queryset.values_list("user_id", flat=True))
    count = 0
    for user in users:
        approve_user_account(user, actor=request.user)
        count += 1
    modeladmin.message_user(
        request,
        f"Підтверджено облікових записів: {count}.",
        level=messages.SUCCESS,
    )


@admin.action(description="Відхилити / відкликати доступ (Reject / Revoke approval)")
def reject_profiles_action(modeladmin, request, queryset):
    _require_superuser(request)
    users = User.objects.filter(pk__in=queryset.values_list("user_id", flat=True))
    count = 0
    for user in users:
        if user.pk == request.user.pk:
            continue
        reject_user_account(user, actor=request.user)
        count += 1
    modeladmin.message_user(
        request,
        f"Відхилено / деактивовано облікових записів: {count}.",
        level=messages.WARNING,
    )


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    model = User
    change_form_template = "accounts/admin/user_change_form.html"

    list_display = (
        "email",
        "full_name",
        "role",
        "registration_info",
        "approval_state",
        "is_active",
        "created_at",
        "quick_actions",
    )
    list_filter = (ApprovalStatusFilter, "role", "is_active", "is_staff", "created_at")
    search_fields = ("email", "full_name", "first_name", "last_name")
    ordering = ("-created_at",)
    readonly_fields = (
        "id",
        "approval_state",
        "last_decision_info",
        "created_at",
        "last_login",
        "date_joined",
    )
    actions = (approve_users_action, reject_users_action)
    inlines = (StudentInline, TeacherInline, AdminProfileInline)

    fieldsets = (
        (None, {"fields": ("id", "email", "password")}),
        (
            "Особисті дані",
            {"fields": ("full_name", "first_name", "last_name", "role", "avatar")},
        ),
        (
            "Статус заявки та доступи",
            {
                "fields": (
                    "approval_state",
                    "last_decision_info",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Дати", {"fields": ("created_at", "last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "full_name",
                    "first_name",
                    "last_name",
                    "role",
                    "password1",
                    "password2",
                    "is_active",
                    "is_staff",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("student_profile", "teacher_profile", "admin_profile")
            .prefetch_related("teacher_profile__subjects")
        )

    def get_urls(self):
        custom = [
            path(
                "<uuid:user_id>/approve/",
                self.admin_site.admin_view(self.approve_user_view),
                name="accounts_user_approve",
            ),
            path(
                "<uuid:user_id>/reject/",
                self.admin_site.admin_view(self.reject_user_view),
                name="accounts_user_reject",
            ),
        ]
        return custom + super().get_urls()

    def _decision_view(self, request, user_id, decision):
        _require_superuser(request)
        target_user = get_object_or_404(User, pk=user_id)
        is_approve = decision == "approve"

        if request.method == "POST":
            if not is_approve and target_user.pk == request.user.pk:
                self.message_user(
                    request,
                    "Неможливо відхилити власний обліковий запис суперкористувача.",
                    level=messages.ERROR,
                )
            elif is_approve:
                approve_user_account(target_user, actor=request.user)
                self.message_user(
                    request,
                    f"Заявку {target_user.email} підтверджено — користувач може увійти.",
                    level=messages.SUCCESS,
                )
            else:
                reject_user_account(target_user, actor=request.user)
                self.message_user(
                    request,
                    f"Заявку {target_user.email} відхилено / доступ відкликано.",
                    level=messages.WARNING,
                )
            next_url = request.POST.get("next") or reverse("admin:accounts_user_changelist")
            return redirect(next_url)

        context = {
            **self.admin_site.each_context(request),
            "title": "Підтвердити заявку" if is_approve else "Відхилити / відкликати доступ",
            "target_user": target_user,
            "decision": decision,
            "registration_info": _registration_summary(target_user),
            "current_status": get_user_approval_status(target_user),
            "next_url": request.GET.get("next") or reverse("admin:accounts_user_changelist"),
            "opts": self.model._meta,
        }
        return render(request, "accounts/admin/confirm_approval.html", context)

    def approve_user_view(self, request, user_id):
        return self._decision_view(request, user_id, "approve")

    def reject_user_view(self, request, user_id):
        return self._decision_view(request, user_id, "reject")

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra = extra_context or {}
        if request.user.is_superuser and object_id:
            target = User.objects.filter(pk=object_id).first()
            if target:
                extra["approval_status"] = get_user_approval_status(target)
                extra["approve_url"] = reverse("admin:accounts_user_approve", args=[target.pk])
                extra["reject_url"] = reverse("admin:accounts_user_reject", args=[target.pk])
                extra["can_reject_target"] = target.pk != request.user.pk
        return super().change_view(request, object_id, form_url, extra_context=extra)

    @admin.display(description="Реєстраційні дані")
    def registration_info(self, obj):
        return _registration_summary(obj)

    @admin.display(description="Стан заявки")
    def approval_state(self, obj):
        return _status_badge_html(get_user_approval_status(obj))

    @admin.display(description="Останнє рішення")
    def last_decision_info(self, obj):
        meta = get_approval_metadata(obj)
        if not meta["reviewed_at"]:
            return "Рішення ще не приймалося"
        when = meta["reviewed_at"].strftime("%d.%m.%Y %H:%M")
        who = meta["reviewed_by"] or "адміністратор"
        return f"{who} · {when}"

    @admin.display(description="Швидкі дії")
    def quick_actions(self, obj):
        approve_url = reverse("admin:accounts_user_approve", args=[obj.pk])
        reject_url = reverse("admin:accounts_user_reject", args=[obj.pk])
        status = get_user_approval_status(obj)
        if status == APPROVAL_APPROVED:
            if obj.is_superuser:
                return format_html(
                    '<span style="color:#536075;font-size:12px;">{}</span>',
                    "Суперадмін",
                )
            return format_html(
                '<a class="button" style="background:#b42318;color:#fff;padding:3px 9px;'
                'border-radius:6px;font-size:11px;text-decoration:none;" href="{}">Відкликати</a>',
                reject_url,
            )
        return format_html(
            '<a class="button" style="background:#425b9a;color:#fff;padding:3px 9px;'
            'border-radius:6px;font-size:11px;text-decoration:none;margin-right:4px;" '
            'href="{}">Підтвердити</a>'
            '<a class="button" style="background:#fce8e6;color:#b42318;padding:3px 9px;'
            'border-radius:6px;font-size:11px;text-decoration:none;" href="{}">Відхилити</a>',
            approve_url,
            reject_url,
        )


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "user_email",
        "user_full_name",
        "grade",
        "classLetter",
        "approval_state",
        "created_at",
    )
    list_filter = (ProfileApprovalStatusFilter, "grade", "classLetter", "user__is_active")
    search_fields = ("user__email", "user__full_name", "classLetter")
    autocomplete_fields = ("user",)
    actions = (approve_profiles_action, reject_profiles_action)

    @admin.display(description="Електронна пошта", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @admin.display(description="ПІБ", ordering="user__full_name")
    def user_full_name(self, obj):
        return obj.user.full_name

    @admin.display(description="Стан заявки")
    def approval_state(self, obj):
        return _status_badge_html(get_user_approval_status(obj.user))

    @admin.display(description="Створено", ordering="user__created_at")
    def created_at(self, obj):
        return obj.user.created_at


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = (
        "user_email",
        "user_full_name",
        "subject_list",
        "approval_state",
        "created_at",
    )
    list_filter = (ProfileApprovalStatusFilter, "user__is_active", "subjects")
    search_fields = ("user__email", "user__full_name", "subjects__name")
    autocomplete_fields = ("user",)
    inlines = (TeacherSubjectInline,)
    actions = (approve_profiles_action, reject_profiles_action)

    @admin.display(description="Електронна пошта", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @admin.display(description="ПІБ", ordering="user__full_name")
    def user_full_name(self, obj):
        return obj.user.full_name

    @admin.display(description="Предмети")
    def subject_list(self, obj):
        return ", ".join(obj.subjects.values_list("name", flat=True)) or "—"

    @admin.display(description="Стан заявки")
    def approval_state(self, obj):
        return _status_badge_html(get_user_approval_status(obj.user))

    @admin.display(description="Створено", ordering="user__created_at")
    def created_at(self, obj):
        return obj.user.created_at


@admin.register(Admin)
class SchoolAdminProfileAdmin(admin.ModelAdmin):
    list_display = ("user_email", "user_full_name", "school_name", "position", "approval_state")
    list_filter = (ProfileApprovalStatusFilter, "school_name", "user__is_active")
    search_fields = ("user__email", "user__full_name", "school_name", "position")
    autocomplete_fields = ("user",)

    @admin.display(description="Електронна пошта", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @admin.display(description="ПІБ", ordering="user__full_name")
    def user_full_name(self, obj):
        return obj.user.full_name

    @admin.display(description="Стан заявки")
    def approval_state(self, obj):
        return _status_badge_html(get_user_approval_status(obj.user))
