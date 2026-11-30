from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Category, Expense


def make_user(email="u@x.com", role=User.Role.USER):
    return User.objects.create_user(email=email, password="Budget123", first_name="U", last_name="Ser", role=role)


def make_expense(user, description="Lunch", amount="100.00", cat=None, date=None):
    cat = cat or Category.objects.get(user=user, name="Food")
    return Expense.objects.create(user=user, category=cat, description=description, amount=Decimal(amount),
                                  expense_date=date or timezone.localdate())


class ExpenseTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.cat = Category.objects.get(user=self.user, name="Food")
        self.client.force_login(self.user)

    def data(self, **over):
        d = {"category": self.cat.pk, "amount": "120.50", "description": "Lunch",
             "expense_date": timezone.localdate().isoformat()}
        d.update(over)
        return d

    def test_default_categories_created_on_signup(self):  # BR-08
        names = set(Category.objects.filter(user=self.user, is_default=True).values_list("name", flat=True))
        self.assertEqual(names, {"Food", "Transportation", "School", "Entertainment", "Other"})

    def test_create_expense_linked_to_user(self):
        resp = self.client.post(reverse("expense_create"), self.data())
        self.assertRedirects(resp, reverse("expense_list"))
        e = Expense.objects.get()
        self.assertEqual(e.user, self.user)
        self.assertEqual(e.amount, Decimal("120.50"))

    def test_validation_rejects_bad_input(self):
        future = (timezone.localdate() + timedelta(days=2)).isoformat()
        bad_cases = [{"amount": "0"}, {"amount": "-5"}, {"amount": "abc"}, {"amount": "1000000"},
                     {"amount": "1.234"}, {"description": "   "}, {"description": "x" * 256},
                     {"expense_date": future}, {"category": ""}]
        for bad in bad_cases:
            resp = self.client.post(reverse("expense_create"), self.data(**bad))
            self.assertEqual(resp.status_code, 200, bad)
        self.assertEqual(Expense.objects.count(), 0)

    def test_update_and_delete(self):
        e = make_expense(self.user)
        self.client.post(reverse("expense_edit", args=[e.pk]), self.data(description="Dinner"))
        e.refresh_from_db()
        self.assertEqual(e.description, "Dinner")
        self.assertEqual(self.client.get(reverse("expense_delete", args=[e.pk])).status_code, 200)
        self.assertTrue(Expense.objects.exists())  # GET alone does not delete
        self.client.post(reverse("expense_delete", args=[e.pk]))
        self.assertFalse(Expense.objects.exists())

    def test_cannot_touch_other_users_records(self):  # BR-07
        other = make_user("o@x.com")
        e = make_expense(other)
        self.assertEqual(self.client.get(reverse("expense_edit", args=[e.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("expense_delete", args=[e.pk])).status_code, 404)
        self.assertEqual(Expense.objects.count(), 1)
        mine = make_expense(self.user, "Mine")
        resp = self.client.get(reverse("expense_list"))
        self.assertEqual(list(resp.context["page"]), [mine])

    def test_cannot_use_another_users_category(self):  # BR-15
        other_cat = Category.objects.get(user=make_user("o@x.com"), name="Food")
        resp = self.client.post(reverse("expense_create"), self.data(category=other_cat.pk))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Expense.objects.count(), 0)

    def test_history_order_and_pagination(self):  # BR-19
        today = timezone.localdate()
        for i in range(12):
            make_expense(self.user, f"E{i}", date=today - timedelta(days=i))
        resp = self.client.get(reverse("expense_list"))
        self.assertEqual(len(resp.context["page"]), 10)
        self.assertEqual(resp.context["page"][0].description, "E0")
        self.assertEqual(len(self.client.get(reverse("expense_list") + "?page=2").context["page"]), 2)

    def test_category_rules(self):
        self.assertEqual(self.client.post(reverse("category_create"), {"name": "food"}).status_code, 200)  # BR-10
        self.assertEqual(self.client.post(reverse("category_create"), {"name": "x" * 31}).status_code, 200)
        self.client.post(reverse("category_create"), {"name": "Pets"})
        pets = Category.objects.get(user=self.user, name="Pets")
        self.assertFalse(pets.is_default)
        self.client.post(reverse("category_edit", args=[pets.pk]), {"name": "Animals"})
        pets.refresh_from_db()
        self.assertEqual(pets.name, "Animals")
        # default categories are protected (BR-09)
        self.client.post(reverse("category_edit", args=[self.cat.pk]), {"name": "Meals"})
        self.client.post(reverse("category_delete", args=[self.cat.pk]))
        self.cat.refresh_from_db()
        self.assertEqual(self.cat.name, "Food")
        # category in use cannot be deleted (BR-11)
        make_expense(self.user, cat=pets)
        self.client.post(reverse("category_delete", args=[pets.pk]))
        self.assertTrue(Category.objects.filter(pk=pets.pk).exists())

    def test_dashboard_shows_total(self):
        make_expense(self.user, amount="100.00")
        make_expense(self.user, amount="50.25")
        self.assertContains(self.client.get(reverse("user_dashboard")), "150.25")

    def test_login_required_and_role_access(self):
        self.client.logout()
        for name in ["expense_list", "expense_create", "category_list", "admin_expense_list"]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertTrue(resp.url.startswith(reverse("login")))
        self.client.force_login(make_user("a@x.com", User.Role.ADMIN))
        self.assertEqual(self.client.get(reverse("expense_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_expense_list")).status_code, 200)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("admin_expense_list")).status_code, 403)

    def test_admin_sees_all_expenses(self):
        make_expense(self.user, "A")
        make_expense(make_user("o@x.com"), "B")
        self.client.force_login(make_user("a@x.com", User.Role.ADMIN))
        resp = self.client.get(reverse("admin_expense_list"))
        self.assertEqual(len(resp.context["page"]), 2)
