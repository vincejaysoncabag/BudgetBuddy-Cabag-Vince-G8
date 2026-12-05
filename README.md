# BudgetBuddy: Track Your Money, Control Your Spending

Django (templates) + PostgreSQL/Supabase.
Phase 1: Account Feature · Phase 2: Core Feature (Expense Tracking)

## Deployment

- Deployment link: **Pending Render deployment**
- GitHub repository: https://github.com/vincejaysoncabag/BudgetBuddy-Cabag-Vince-G8
- Hosting configuration: `render.yaml` (Render free web service, deployed from `main`)
- Database: hosted Supabase PostgreSQL. Configure the Render environment variables listed below; never put the database password or production `SECRET_KEY` in the repository.

### Render environment variables

Render supplies its assigned hostname and public URL to the application, which adds them to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically. If you add a custom domain, add its hostname to `ALLOWED_HOSTS` and its HTTPS origin to `CSRF_TRUSTED_ORIGINS`. Set the Supabase `DB_PASSWORD` in Render's environment settings. Keep `DEBUG=False`, `SECURE_COOKIES=True`, `SECURE_SSL_REDIRECT=True`, `SECURE_HSTS_SECONDS=31536000`, and `DB_SSLMODE=require`.

### Deployment steps

1. Merge deployment changes into `develop`, then open and merge the `develop` to `main` pull request.
2. In Render, create a Blueprint from this public repository and use `render.yaml`. The web service is configured to deploy the `main` branch.
3. Set `DB_PASSWORD` in the service environment. Keep all credentials private.
4. Deploy. The build installs requirements and collects static assets; the start command applies migrations and starts Gunicorn.
5. With the production environment variables configured on a trusted workstation, run `python manage.py createsuperuser` to create the admin test account in the hosted database. Create a registered-user test account through `/register/`, then add representative categories and expenses through the web app.
6. Record the actual deployment URL and the two provisioned test emails and test passwords in the submission copy of this README. Use test-only passwords and provide this file to the instructor as required.
7. Open the public HTTPS URL in a private browser window. Check login for both roles, the expense workflow, static assets and an invalid URL (custom 404).

### Test accounts

The hosted database has not yet been provisioned. Add one working account per role here after deployment; use test-only passwords, never personal account passwords.

| Role | Test email | Test password |
| --- | --- | --- |
| Admin | To be created on the hosted database | To be set for this test account |
| Registered User | To be registered on the hosted database | To be set for this test account |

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
