from django.urls import path, register_converter

from . import views


class SmallIntConverter:
    """IDs of at most 9 digits. A longer number in the URL is simply a 404, never a database error."""

    regex = r"[0-9]{1,9}"

    def to_python(self, value):
        return int(value)

    def to_url(self, value):
        return str(value)


register_converter(SmallIntConverter, "smallint")

urlpatterns = [
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.expense_create, name="expense_create"),
    path("expenses/all/", views.admin_expense_list, name="admin_expense_list"),
    path("expenses/<smallint:pk>/edit/", views.expense_edit, name="expense_edit"),
    path("expenses/<smallint:pk>/delete/", views.expense_delete, name="expense_delete"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_create, name="category_create"),
    path("categories/<smallint:pk>/edit/", views.category_edit, name="category_edit"),
    path("categories/<smallint:pk>/delete/", views.category_delete, name="category_delete"),
]
