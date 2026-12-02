"""PD3 hardening tests for the Expense Management core feature."""
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from django.views.defaults import server_error

from accounts.models import User

from .models import Category, Expense
from .tests import make_expense, make_user


class ErrorPageTests(TestCase):
    def test_unknown_url_shows_custom_404(self):
        resp = self.client.get("/no-such-page/")
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page not found", status_code=404)

    def test_missing_expense_id_shows_custom_404(self):
        self.client.force_login(make_user())
        resp = self.client.get(reverse("expense_edit", args=[999999]))
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page not found", status_code=404)

    def test_absurdly_long_id_is_404_not_a_crash(self):
        self.client.force_login(make_user())
        for url in ["/expenses/99999999999999999999999/edit/", "/categories/99999999999999999999999/delete/"]:
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_custom_500_page_has_no_traceback(self):
        resp = server_error(RequestFactory().get("/"))
        self.assertEqual(resp.status_code, 500)
        self.assertIn(b"Something went wrong", resp.content)
        self.assertNotIn(b"Traceback", resp.content)

    def test_wrong_role_sees_custom_403_page(self):
        self.client.force_login(make_user("a@x.com", User.Role.ADMIN))
        resp = self.client.get(reverse("expense_list"))
        self.assertContains(resp, "Access denied", status_code=403)


class RobustInputTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.client.force_login(self.user)

    def test_garbage_category_filter_and_page_do_not_crash(self):
        for qs in ["?category=abc", "?category=99999999999999999999999", "?category=-1",
                   "?page=abc", "?page=99999", "?page=-3"]:
            self.assertEqual(self.client.get(reverse("expense_list") + qs).status_code, 200, qs)

    def test_whitespace_only_category_name_rejected(self):
        resp = self.client.post(reverse("category_create"), {"name": "     "})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Category.objects.filter(user=self.user, is_default=False).exists())


class SecurityTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.other = make_user("o@x.com")
        self.client.force_login(self.user)

    def test_csrf_token_required_on_post(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        cat = Category.objects.get(user=self.user, name="Food")
        resp = strict.post(reverse("expense_create"), {
            "category": cat.pk, "amount": "10", "description": "x",
            "expense_date": timezone.localdate().isoformat()})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Expense.objects.count(), 0)

    def test_get_request_never_deletes(self):
        e = make_expense(self.user)
        self.client.get(reverse("expense_delete", args=[e.pk]))
        self.assertTrue(Expense.objects.filter(pk=e.pk).exists())

    def test_cannot_change_other_users_expense_by_post(self):
        e = make_expense(self.other, "Secret")
        cat = Category.objects.get(user=self.other, name="Food")
        resp = self.client.post(reverse("expense_edit", args=[e.pk]), {
            "category": cat.pk, "amount": "1.00", "description": "Hacked",
            "expense_date": timezone.localdate().isoformat()})
        self.assertEqual(resp.status_code, 404)
        e.refresh_from_db()
        self.assertEqual(e.description, "Secret")

    def test_cannot_touch_other_users_category(self):
        cat = Category.objects.create(user=self.other, name="Pets")
        self.assertEqual(self.client.get(reverse("category_edit", args=[cat.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("category_delete", args=[cat.pk])).status_code, 404)
        self.assertTrue(Category.objects.filter(pk=cat.pk).exists())

    def test_admin_cannot_use_user_only_post_views(self):
        self.client.force_login(make_user("a@x.com", User.Role.ADMIN))
        resp = self.client.post(reverse("expense_create"), {"amount": "5"})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Expense.objects.count(), 0)

    def test_admin_list_is_read_only_overview(self):
        make_expense(self.user, "Mine")
        self.client.force_login(make_user("a@x.com", User.Role.ADMIN))
        resp = self.client.get(reverse("admin_expense_list"))
        self.assertNotContains(resp, "/edit/")
        self.assertNotContains(resp, "/delete/")


class DataIntegrityTests(TestCase):
    def test_database_rejects_zero_or_oversized_amount(self):
        user = make_user()
        cat = Category.objects.get(user=user, name="Food")
        for bad in [Decimal("0.00"), Decimal("-1.00"), Decimal("1000000.00")]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Expense.objects.create(user=user, category=cat, amount=bad, description="x",
                                       expense_date=timezone.localdate())

    def test_default_categories_are_not_duplicated(self):
        user = make_user()
        self.client.force_login(user)
        for _ in range(3):
            self.client.get(reverse("category_list"))
        self.assertEqual(Category.objects.filter(user=user).count(), 5)

    def test_registration_saves_user_and_default_categories_together(self):
        resp = self.client.post(reverse("register"), {
            "first_name": "Ana", "last_name": "Cruz", "email": "ana@x.com",
            "password1": "Budget123", "password2": "Budget123"})
        self.assertRedirects(resp, reverse("login"))
        user = User.objects.get(email="ana@x.com")
        self.assertEqual(Category.objects.filter(user=user, is_default=True).count(), 5)

    def test_deleting_user_removes_their_records(self):
        user = make_user()
        make_expense(user)
        user.delete()
        self.assertEqual(Expense.objects.count(), 0)
        self.assertEqual(Category.objects.count(), 0)
