from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.db.models.deletion import RestrictedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import User

from .forms import CategoryForm, ExpenseForm
from .models import Category, Expense, ensure_default_categories

# Role and login are checked here, in the view itself (not only by hiding links in templates).
user_only = role_required(User.Role.USER)
admin_only = role_required(User.Role.ADMIN)


# ---------- Expenses (Registered User, own records only: BR-07) ----------

@user_only
def expense_list(request):
    ensure_default_categories(request.user)
    expenses = Expense.objects.filter(user=request.user).select_related("category")
    selected = request.GET.get("category", "")
    # Only short, numeric values are used as a filter; anything else is ignored.
    if selected.isdigit() and len(selected) <= 9:
        expenses = expenses.filter(category_id=int(selected))
    else:
        selected = ""
    total = expenses.aggregate(t=Sum("amount"))["t"] or 0
    page = Paginator(expenses, 10).get_page(request.GET.get("page"))  # BR-19; bad page numbers are handled
    return render(request, "expenses/expense_list.html", {
        "page": page, "categories": Category.objects.filter(user=request.user),
        "selected": selected, "total": total,
    })


@user_only
def expense_create(request):
    ensure_default_categories(request.user)
    form = ExpenseForm(request.user, request.POST or None, initial={"expense_date": timezone.localdate()})
    if request.method == "POST":
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            messages.success(request, "Expense added.")
            return redirect("expense_list")  # redirect after POST prevents duplicate submission on refresh
        messages.error(request, "Expense not saved. Please fix the errors below.")
    return render(request, "expenses/expense_form.html", {"form": form, "heading": "Add expense"})


@user_only
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)  # others' records -> 404
    form = ExpenseForm(request.user, request.POST or None, instance=expense)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Expense updated.")
            return redirect("expense_list")
        messages.error(request, "Expense not updated. Please fix the errors below.")
    return render(request, "expenses/expense_form.html", {"form": form, "heading": "Edit expense"})


@user_only
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":  # BR-17: confirmation page, then permanent delete (POST only)
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("expense_list")
    return render(request, "expenses/confirm_delete.html", {"obj": expense, "kind": "expense"})


# ---------- Categories ----------

@user_only
def category_list(request):
    ensure_default_categories(request.user)
    categories = Category.objects.filter(user=request.user).annotate(expense_count=Count("expenses"))
    return render(request, "expenses/category_list.html", {"categories": categories})


@user_only
def category_create(request):
    ensure_default_categories(request.user)
    form = CategoryForm(request.user, request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, "Category added.")
            return redirect("category_list")
        messages.error(request, "Category not saved. Please fix the errors below.")
    return render(request, "expenses/category_form.html", {"form": form, "heading": "Add category"})


@user_only
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if category.is_default:  # BR-09
        messages.error(request, "Default categories cannot be renamed.")
        return redirect("category_list")
    form = CategoryForm(request.user, request.POST or None, instance=category)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect("category_list")
        messages.error(request, "Category not updated. Please fix the errors below.")
    return render(request, "expenses/category_form.html", {"form": form, "heading": "Rename category"})


@user_only
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if category.is_default:  # BR-09
        messages.error(request, "Default categories cannot be deleted.")
        return redirect("category_list")
    if request.method == "POST":
        try:
            category.delete()  # on_delete=RESTRICT blocks this while expenses use the category (BR-11)
        except RestrictedError:
            messages.error(request, "This category still has expenses. Move or delete them first.")
        else:
            messages.success(request, "Category deleted.")
        return redirect("category_list")
    return render(request, "expenses/confirm_delete.html", {"obj": category, "kind": "category"})


# ---------- Admin: read-only overview of every user's expenses ----------

@admin_only
def admin_expense_list(request):
    expenses = Expense.objects.select_related("user", "category")
    total = expenses.aggregate(t=Sum("amount"))["t"] or 0
    page = Paginator(expenses, 20).get_page(request.GET.get("page"))
    return render(request, "expenses/admin_expense_list.html", {"page": page, "total": total})
