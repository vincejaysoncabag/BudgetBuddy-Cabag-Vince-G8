from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction

DEFAULT_CATEGORIES = ["Food", "Transportation", "School", "Entertainment", "Other"]


class Category(models.Model):
    """Default or user-defined category (User 1 --- 1..* Category). BR-08 to BR-11."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=30)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "name"]
        verbose_name_plural = "categories"
        constraints = [models.UniqueConstraint(fields=["user", "name"], name="unique_category_per_user")]

    def __str__(self):
        return self.name


class Expense(models.Model):
    """A manually recorded expense (User 1 --- 0..* Expense, Category 1 --- 0..* Expense). BR-12 to BR-16."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="expenses")
    category = models.ForeignKey(Category, on_delete=models.RESTRICT, related_name="expenses")  # BR-11: blocks deleting a used category, but still allows deleting the whole user
    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("999999.99"))])
    expense_date = models.DateField()
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-expense_date", "-created_at"]  # BR-19
        indexes = [models.Index(fields=["user", "expense_date"])]
        constraints = [  # database-level safety net behind the form validators (BR-13)
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="expense_amount_gt_0"),
            models.CheckConstraint(condition=models.Q(amount__lte=Decimal("999999.99")),
                                   name="expense_amount_lte_max"),
        ]

    def __str__(self):
        return f"{self.description} ({self.amount})"


def ensure_default_categories(user):
    """BR-08: every account has the five default categories. Safe to call repeatedly."""
    with transaction.atomic():
        existing = {n.lower() for n in Category.objects.filter(user=user).values_list("name", flat=True)}
        missing = [Category(user=user, name=n, is_default=True)
                   for n in DEFAULT_CATEGORIES if n.lower() not in existing]
        if missing:
            Category.objects.bulk_create(missing, ignore_conflicts=True)
