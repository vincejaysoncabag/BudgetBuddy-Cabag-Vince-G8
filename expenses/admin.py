from django.contrib import admin

from .models import Category, Expense


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "is_default")
    list_filter = ("is_default",)
    search_fields = ("name", "user__email")


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("description", "amount", "expense_date", "category", "user")
    list_filter = ("category", "expense_date")
    search_fields = ("description", "user__email")
