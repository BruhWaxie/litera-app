"""Focused Sprint 1 tests for registration, login, pending approval, and admin."""
import json

from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Admin, Student, Subject, Teacher, TeacherSubject, User


class AccountsApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.math = Subject.objects.get(slug="matematyka")
        self.informatics = Subject.objects.get(slug="informatyka")

    def _post_json(self, url, data, client=None, **extra):
        target = client or self.client
        return target.post(
            url,
            data=json.dumps(data),
            content_type="application/json",
            **extra,
        )

    def test_subjects_seeded_from_migration(self):
        resp = self.client.get(reverse("subjects"))
        self.assertEqual(resp.status_code, 200)
        names = [item["name"] for item in resp.json()["subjects"]]
        self.assertEqual(
            names,
            [
                "Математика",
                "Українська мова",
                "Історія",
                "Англійська мова",
                "Біологія",
                "Інформатика",
            ],
        )

    def test_student_registration_creates_pending_user_and_profile(self):
        resp = self._post_json(
            reverse("register-student"),
            {
                "first_name": "Олена",
                "last_name": "Коваленко",
                "patronymic": "Ігорівна",
                "email": "Olena.Kovalenko@Example.com",
                "password": "StrongPassword!2026",
                "grade": 7,
                "classLetter": "а",
            },
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(body["status"], "pending_approval")

        user = User.objects.get(email="olena.kovalenko@example.com")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertFalse(user.is_active)
        self.assertEqual(user.full_name, "Коваленко Олена Ігорівна")
        self.assertTrue(user.check_password("StrongPassword!2026"))

        profile = Student.objects.get(user=user)
        self.assertEqual(profile.grade, 7)
        self.assertEqual(profile.classLetter, "А")

    def test_student_registration_validation_and_duplicate_email(self):
        bad = self._post_json(
            reverse("register-student"),
            {
                "first_name": "",
                "last_name": "Коваленко",
                "email": "not-an-email",
                "password": "123",
                "grade": 15,
                "classLetter": "",
            },
        )
        self.assertEqual(bad.status_code, 400)
        errors = bad.json()["errors"]
        self.assertIn("first_name", errors)
        self.assertIn("email", errors)
        self.assertIn("password", errors)
        self.assertIn("grade", errors)
        self.assertIn("classLetter", errors)

        User.objects.create_user(
            email="dup@example.com",
            password="StrongPassword!2026",
            full_name="Тест Дублікат",
            role=User.Role.STUDENT,
        )
        dup = self._post_json(
            reverse("register-student"),
            {
                "first_name": "Іван",
                "last_name": "Франко",
                "email": "dup@example.com",
                "password": "StrongPassword!2026",
                "grade": 10,
                "classLetter": "Б",
            },
        )
        self.assertEqual(dup.status_code, 409)

    def test_teacher_registration_creates_pending_user_and_subject_links(self):
        resp = self._post_json(
            reverse("register-teacher"),
            {
                "first_name": "Тетяна",
                "last_name": "Мельник",
                "patronymic": "Петрівна",
                "email": "teacher@example.com",
                "password": "StrongPassword!2026",
                "subject_ids": [self.math.id, self.informatics.id],
            },
        )
        self.assertEqual(resp.status_code, 201)
        user = User.objects.get(email="teacher@example.com")
        self.assertEqual(user.role, User.Role.TEACHER)
        self.assertFalse(user.is_active)
        teacher = Teacher.objects.get(user=user)
        linked = set(teacher.subjects.values_list("slug", flat=True))
        self.assertEqual(linked, {"matematyka", "informatyka"})

    def test_teacher_registration_rejects_empty_or_invalid_subjects(self):
        empty = self._post_json(
            reverse("register-teacher"),
            {
                "first_name": "Тетяна",
                "last_name": "Мельник",
                "email": "teacher2@example.com",
                "password": "StrongPassword!2026",
                "subject_ids": [],
            },
        )
        self.assertEqual(empty.status_code, 400)
        self.assertIn("subject_ids", empty.json()["errors"])

        unknown = self._post_json(
            reverse("register-teacher"),
            {
                "first_name": "Тетяна",
                "last_name": "Мельник",
                "email": "teacher3@example.com",
                "password": "StrongPassword!2026",
                "subject_ids": [99999],
            },
        )
        self.assertEqual(unknown.status_code, 400)
        self.assertIn("subject_ids", unknown.json()["errors"])

    def test_login_pending_vs_invalid_credentials(self):
        User.objects.create_user(
            email="pending@example.com",
            password="StrongPassword!2026",
            full_name="Очікує Учень",
            role=User.Role.STUDENT,
            is_active=False,
        )

        # Valid password, still pending approval -> 403
        pending_resp = self._post_json(
            reverse("auth-login"),
            {"email": "pending@example.com", "password": "StrongPassword!2026"},
        )
        self.assertEqual(pending_resp.status_code, 403)
        self.assertEqual(pending_resp.json()["code"], "pending_approval")
        self.assertEqual(self.client.get(reverse("auth-me")).status_code, 401)

        # Wrong password on pending account -> 401 (no account enumeration)
        wrong_pw_pending = self._post_json(
            reverse("auth-login"),
            {"email": "pending@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(wrong_pw_pending.status_code, 401)
        self.assertEqual(wrong_pw_pending.json()["code"], "invalid_credentials")

        # Unknown email -> 401
        unknown_resp = self._post_json(
            reverse("auth-login"),
            {"email": "nobody@example.com", "password": "StrongPassword!2026"},
        )
        self.assertEqual(unknown_resp.status_code, 401)
        self.assertEqual(unknown_resp.json()["code"], "invalid_credentials")

    def test_login_me_and_logout_for_approved_student(self):
        user = User.objects.create_user(
            email="active@example.com",
            password="StrongPassword!2026",
            first_name="Андрій",
            last_name="Шевченко",
            full_name="Шевченко Андрій",
            role=User.Role.STUDENT,
            is_active=True,
        )
        Student.objects.create(user=user, grade=10, classLetter="Б")

        login_resp = self._post_json(
            reverse("auth-login"),
            {"email": "active@example.com", "password": "StrongPassword!2026"},
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertEqual(login_resp.json()["user"]["student"], {"grade": 10, "classLetter": "Б"})

        me_resp = self.client.get(reverse("auth-me"))
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["user"]["email"], "active@example.com")

        logout_resp = self._post_json(reverse("auth-logout"), {})
        self.assertEqual(logout_resp.status_code, 200)
        self.assertEqual(self.client.get(reverse("auth-me")).status_code, 401)

    def test_csrf_enforced_on_post_endpoints(self):
        csrf_client = Client(enforce_csrf_checks=True)
        missing = self._post_json(reverse("auth-logout"), {}, client=csrf_client)
        self.assertEqual(missing.status_code, 403)

        token_resp = csrf_client.get(reverse("auth-csrf"))
        self.assertEqual(token_resp.status_code, 200)
        token = token_resp.json()["csrfToken"]

        allowed = self._post_json(
            reverse("auth-logout"),
            {},
            client=csrf_client,
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(allowed.status_code, 200)

    def test_teacher_subject_unique_constraint(self):
        user = User.objects.create_user(
            email="uniq@example.com",
            password="StrongPassword!2026",
            full_name="Вчитель Унікальний",
            role=User.Role.TEACHER,
        )
        teacher = Teacher.objects.create(user=user)
        TeacherSubject.objects.create(teacher=teacher, subject=self.math)
        with self.assertRaises(IntegrityError):
            TeacherSubject.objects.create(teacher=teacher, subject=self.math)

    def test_admin_access_and_bulk_approval_action(self):
        superuser = User.objects.create_superuser(
            email="director@school.lviv.ua",
            password="AdminPassword!2026",
            full_name="Директор Ліцею",
        )
        Admin.objects.create(
            user=superuser,
            school_name="Львівський ліцей",
            position="Директор",
        )
        pending_student = User.objects.create_user(
            email="waiting@example.com",
            password="StrongPassword!2026",
            full_name="Очікує Підтвердження",
            role=User.Role.STUDENT,
            is_active=False,
        )
        Student.objects.create(user=pending_student, grade=8, classLetter="В")

        # Non-staff user cannot access Django Admin
        self.client.force_login(pending_student)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.logout()

        # Staff admin can view all Sprint 1 changelists and approve accounts
        self.client.force_login(superuser)
        for path in (
            "/admin/",
            "/admin/accounts/user/",
            "/admin/accounts/student/",
            "/admin/accounts/teacher/",
            "/admin/accounts/admin/",
            "/admin/accounts/subject/",
        ):
            self.assertEqual(self.client.get(path).status_code, 200, f"Failed for {path}")

        resp = self.client.post(
            "/admin/accounts/user/",
            {
                "action": "approve_users_action",
                "_selected_action": [str(pending_student.pk)],
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        pending_student.refresh_from_db()
        self.assertTrue(pending_student.is_active)

    def test_full_superuser_approval_lifecycle_student_and_teacher(self):
        superuser = User.objects.create_superuser(
            email="super@school.lviv.ua",
            password="AdminPassword!2026",
            full_name="Суперадмін Школи",
        )

        # 1. Register Student & Teacher
        student_reg = self._post_json(
            reverse("register-student"),
            {
                "first_name": "Марія",
                "last_name": "Бойко",
                "patronymic": "Іванівна",
                "email": "maria.student@example.com",
                "password": "StrongPassword!2026",
                "grade": 9,
                "classLetter": "А",
            },
        )
        self.assertEqual(student_reg.status_code, 201)

        teacher_reg = self._post_json(
            reverse("register-teacher"),
            {
                "first_name": "Олег",
                "last_name": "Козак",
                "email": "oleh.teacher@example.com",
                "password": "StrongPassword!2026",
                "subject_ids": [self.math.id],
            },
        )
        self.assertEqual(teacher_reg.status_code, 201)

        student = User.objects.get(email="maria.student@example.com")
        teacher = User.objects.get(email="oleh.teacher@example.com")

        # 2. Both blocked while pending
        for email in (student.email, teacher.email):
            blocked = self._post_json(
                reverse("auth-login"),
                {"email": email, "password": "StrongPassword!2026"},
            )
            self.assertEqual(blocked.status_code, 403)
            self.assertEqual(blocked.json()["code"], "pending_approval")
            self.assertEqual(blocked.json()["approval_status"], "PENDING")

        # 3. Superuser sees both under Pending filter & approves Student via single-record endpoint
        self.client.force_login(superuser)
        pending_list = self.client.get("/admin/accounts/user/?approval_status=pending")
        self.assertEqual(pending_list.status_code, 200)
        self.assertContains(pending_list, student.email)
        self.assertContains(pending_list, teacher.email)

        # Change view renders quick approval control for superuser
        change_page = self.client.get(f"/admin/accounts/user/{student.pk}/change/")
        self.assertEqual(change_page.status_code, 200)
        self.assertContains(change_page, "Підтвердити заявку")

        # Single-record approve (POST)
        approve_student = self.client.post(
            reverse("admin:accounts_user_approve", args=[student.pk]),
            follow=True,
        )
        self.assertEqual(approve_student.status_code, 200)
        student.refresh_from_db()
        self.assertTrue(student.is_active)

        # Bulk approve Teacher
        self.client.post(
            "/admin/accounts/user/",
            {"action": "approve_users_action", "_selected_action": [str(teacher.pk)]},
            follow=True,
        )
        teacher.refresh_from_db()
        self.assertTrue(teacher.is_active)

        # Both now appear under Approved filter
        approved_list = self.client.get("/admin/accounts/user/?approval_status=approved")
        self.assertContains(approved_list, student.email)
        self.assertContains(approved_list, teacher.email)
        self.client.logout()

        # 4. Both can log in and access /api/auth/me/
        for email in (student.email, teacher.email):
            ok = self._post_json(
                reverse("auth-login"),
                {"email": email, "password": "StrongPassword!2026"},
            )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(self.client.get(reverse("auth-me")).status_code, 200)
            self._post_json(reverse("auth-logout"), {})

        # 5. Superuser rejects/revokes Student -> blocked with account_rejected & shown in Rejected filter
        self.client.force_login(superuser)
        self.client.post(
            reverse("admin:accounts_user_reject", args=[student.pk]),
            follow=True,
        )
        student.refresh_from_db()
        self.assertFalse(student.is_active)
        rejected_list = self.client.get("/admin/accounts/user/?approval_status=rejected")
        self.assertContains(rejected_list, student.email)
        pending_after = self.client.get("/admin/accounts/user/?approval_status=pending")
        self.assertNotContains(pending_after, student.email)
        self.client.logout()

        revoked_login = self._post_json(
            reverse("auth-login"),
            {"email": student.email, "password": "StrongPassword!2026"},
        )
        self.assertEqual(revoked_login.status_code, 403)
        self.assertEqual(revoked_login.json()["code"], "account_rejected")
        self.assertEqual(revoked_login.json()["approval_status"], "REJECTED")

        # 6. Non-superuser staff member cannot invoke approval endpoint
        staff_user = User.objects.create_user(
            email="staff@school.lviv.ua",
            password="StaffPassword!2026",
            full_name="Звичайний персонал",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=False,
        )
        self.client.force_login(staff_user)
        forbidden = self.client.post(reverse("admin:accounts_user_approve", args=[student.pk]))
        self.assertEqual(forbidden.status_code, 403)

