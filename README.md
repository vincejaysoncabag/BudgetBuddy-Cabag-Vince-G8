# BudgetBuddy: Track Your Money, Control Your Spending

Django (templates) + PostgreSQL/Supabase.
Phase 1: Account Feature · Phase 2: Core Feature (Expense Tracking)

## Deployment

- Deployment link: https://budgetbuddy-cabag-vince-g8.onrender.com
- GitHub repository: https://github.com/vincejaysoncabag/BudgetBuddy-Cabag-Vince-G8
- Hosting configuration: `render.yaml` (Render free web service, deployed from `main`)
- Database: hosted Supabase PostgreSQL. Configure the Render environment variables listed below; never put the database password or production `SECRET_KEY` in the repository.

### Render environment variables

Render supplies its assigned hostname and public URL to the application, which adds them to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically. If you add a custom domain, add its hostname to `ALLOWED_HOSTS` and its HTTPS origin to `CSRF_TRUSTED_ORIGINS`. Set the Supabase `DB_PASSWORD` in Render's environment settings. Keep `DEBUG=False`, `SECURE_COOKIES=True`, `SECURE_SSL_REDIRECT=True`, `SECURE_HSTS_SECONDS=31536000`, and `DB_SSLMODE=require`.

### Deployment steps followed

1. Created the Render Blueprint from this public repository and configured the service to deploy the `main` branch.
2. Set the Supabase `DB_PASSWORD` in Render's environment settings; the database password and generated `SECRET_KEY` are not stored in this repository.
3. Render installed requirements, collected static assets, applied migrations, and started the app with Gunicorn.
4. Confirmed the public HTTPS site opens, registration and login work, a sample expense can be saved, and an invalid URL shows the custom 404 page.

Render's free service may spin down while idle, which can make the first request slower.

### Test accounts

These test-only accounts are provisioned in the hosted database. Do not reuse these passwords for any personal account.

| Role | Test email | Test password |
| --- | --- | --- |
| Admin | budgetbuddy.demo.admin@example.com | BBTest26!Budget |
| Registered User | budgetbuddy.demo.user@example.com | BBTest26!User |

## Core feature: Expense Management (SDD F-02, F-03, F-04)
Registered users record where their money goes.
- **Categories (F-02):** every account gets the five default categories (Food, Transportation, School, Entertainment, Other), which are locked. Users add, rename, and delete their own (1-30 chars, unique per user, case-insensitive). A category with expenses cannot be deleted.
- **Expenses (F-03):** add, edit, and delete expenses with amount (0.01 to 999,999.99, 2 decimals), date (not in the future), description (1-255 chars), and one of the user's own categories. Deleting asks for confirmation.
- **History (F-04):** newest first, 10 per page, filterable by category.
- **Dashboards:** the user dashboard shows total spent, this month, record count, and the 5 latest expenses. The admin dashboard shows overall stats and a read-only list of all users' expenses.
- **Access:** login required; users only see and change their own records (others' records return 404); admins get 403 on user pages.

Not in this phase: budgets and remaining-budget calculation (F-05).

### Data model
`User 1-0..* Expense`, `User 1-1..* Category`, `Category 1-0..* Expense` (ON DELETE PROTECT)

## Setup
```bash
python -m venv venv
venv\Scripts\activate          # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # then fill in your database credentials
python manage.py makemigrations accounts expenses
python manage.py migrate
python manage.py createsuperuser   # creates an Admin-role account
python manage.py runserver
python manage.py test              # run the test suite
```

## Running the tests
```bash
python manage.py test
```
Tests run on a temporary in-memory SQLite database (see `TESTING` in `config/settings.py`), so they never touch your Supabase data and finish cleanly. To run only the expense tests: `python manage.py test expenses`.

## Hardening (Project Development 3)
- Custom 404, 403 and 500 pages; DEBUG and SECRET_KEY are controlled from `.env`.
- Every expense and category view requires login and checks the role inside the view.
- Records are looked up with `get_object_or_404(..., user=request.user)`, so changing an ID in the URL cannot open another user's record. IDs in expense and category URLs are limited to 9 digits.
- Delete and logout use POST only; every POST form has a CSRF token.
- Database CHECK constraints on expense amounts; registration saves the user and default categories in one transaction.

## Roles
- **Registered User**: created through /register/. Manages their own categories and expenses.
- **Admin**: created with `createsuperuser` (or by an admin in /django-admin/). Sees the admin dashboard and all expenses (read-only).

Opening the other role's pages returns 403; logged-out visitors are redirected to /login/.
