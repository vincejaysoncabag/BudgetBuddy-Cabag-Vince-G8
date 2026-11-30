from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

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
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="expenses")  # BR-11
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

    def __str__(self):
        return f"{self.description} ({self.amount})"


def ensure_default_categories(user):
    """BR-08: every account has the five default categories. Safe to call repeatedly."""
    existing = {n.lower() for n in Category.objects.filter(user=user).values_list("name", flat=True)}
    for name in DEFAULT_CATEGORIES:
        if name.lower() not in existing:
            Category.objects.create(user=user, name=name, is_default=True)
