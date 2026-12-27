"""URL routes for the accounts API."""
from django.urls import path

from . import views

urlpatterns = [
    path("auth/csrf/", views.csrf_view, name="auth-csrf"),
    path("subjects/", views.subjects_view, name="subjects"),
    path("auth/register/student/", views.register_student_view, name="register-student"),
    path("auth/register/teacher/", views.register_teacher_view, name="register-teacher"),
    path("auth/login/", views.login_view, name="auth-login"),
    path("auth/logout/", views.logout_view, name="auth-logout"),
    path("auth/me/", views.me_view, name="auth-me"),
]
