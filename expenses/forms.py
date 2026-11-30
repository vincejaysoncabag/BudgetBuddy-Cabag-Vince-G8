from django import forms
from django.utils import timezone

from .models import Category, Expense


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not 1 <= len(name) <= 30:
            raise forms.ValidationError("Category name must be 1 to 30 characters.")
        clash = Category.objects.filter(user=self.user, name__iexact=name).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("You already have a category with this name.")  # BR-10
        return name


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["category", "amount", "expense_date", "description"]
        labels = {"expense_date": "Date"}
        widgets = {"expense_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # BR-15: only the user's own categories can be chosen.
        self.fields["category"].queryset = Category.objects.filter(user=user)
        self.fields["category"].empty_label = "Choose a category"

    def clean_description(self):
        text = self.cleaned_data["description"].strip()
        if not 1 <= len(text) <= 255:
            raise forms.ValidationError("Description must be 1 to 255 characters.")  # BR-16
        return text

    def clean_expense_date(self):
        date = self.cleaned_data["expense_date"]
        if date > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")  # BR-14
        return date
