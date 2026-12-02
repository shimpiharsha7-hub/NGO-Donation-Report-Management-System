# NGO Donation & Report Management System

A minimal Django web app for an NGO to **receive online donations through Razorpay**, **track every donation**, and **generate reports**.

## Features

| For donors | For NGO staff (admin) |
|---|---|
| View active campaigns with progress bars | Secure staff login |
| Donate by UPI, card or netbanking (Razorpay) | Dashboard: total collected, donors, average, failed/pending |
| Instant printable receipt (save as PDF) | Campaign-wise and month-wise reports |
| | Filter by date range, campaign, status |
| | Export report to CSV (opens in Excel) |
| | Add/edit campaigns and view donations in the Django Admin |

## Tech stack
Python 3.12 · Django 5 · SQLite (local) / PostgreSQL (production) · Razorpay Checkout · Whitenoise · Gunicorn · Render (hosting) · Neon (free PostgreSQL)

## Project structure
```
ngo_donation/
├── manage.py
├── requirements.txt      # Python packages
├── build.sh              # build script run by Render
├── .env.example          # sample environment variables
├── ngo_project/          # project settings and main URLs
├── donations/            # main app
│   ├── models.py         # Campaign, Donation tables
│   ├── forms.py          # donation form + report filters
│   ├── payments.py       # Razorpay order + signature verification
│   ├── views.py          # all pages and reports
│   ├── admin.py          # Django admin config
│   └── tests.py          # automated tests
├── templates/            # HTML pages
└── static/css/style.css
```

---

## 1. Get Razorpay test keys (5 minutes)
1. Sign up at https://dashboard.razorpay.com (no KYC needed for **Test Mode**).
2. Make sure the toggle at the top says **Test Mode**.
3. Go to **Account & Settings → API Keys → Generate Key**.
4. Copy the **Key ID** (starts with `rzp_test_`) and the **Key Secret** (shown only once).

## 2. Run it on your computer
```bash
cd ngo_donation
python -m venv venv
# Windows:  venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

copy .env.example .env        # Windows  (Mac/Linux: cp .env.example .env)
# open .env and paste your Razorpay test keys

python manage.py migrate
python manage.py createsuperuser   # your admin login
python manage.py runserver
```
Open http://127.0.0.1:8000

- Log in at **/login/** → open **Admin** → add 2–3 **Campaigns**.
- Log out, go to **Donate**, and pay with test details:
  - UPI ID: `success@razorpay` (simulates a successful payment)
  - Or any test card from Razorpay docs: https://razorpay.com/docs/payments/payments/test-card-details/
- You'll land on the receipt page. Log back in and open **Dashboard** to see reports.

Run the automated tests:
```bash
python manage.py test
```

## 3. Deploy for free (Render + Neon)

Render's free PostgreSQL is deleted after 30 days, so use **Neon** (free, permanent) for the database and **Render** for the website.

### a) Push the code to GitHub
```bash
git init
git add .
git commit -m "NGO donation system"
git branch -M main
git remote add origin https://github.com/<your-username>/ngo-donation.git
git push -u origin main
```
(`.env` and `db.sqlite3` are in `.gitignore`, so your secrets aren't uploaded.)

### b) Create the database on Neon
1. Sign up at https://neon.tech → **Create project**.
2. Copy the **connection string** (looks like `postgresql://...neon.tech/neondb?sslmode=require`).

### c) Create the web service on Render
1. Sign up at https://render.com with GitHub → **New → Web Service** → pick your repo.
2. Settings:
   - **Language/Runtime:** Python
   - **Build Command:** `bash build.sh`
   - **Start Command:** `gunicorn ngo_project.wsgi:application`
   - **Instance type:** Free
3. **Environment variables** (Add Environment Variable):

| Key | Value |
|---|---|
| `PYTHON_VERSION` | `3.12.8` |
| `SECRET_KEY` | any long random string |
| `DEBUG` | `False` |
| `DATABASE_URL` | your Neon connection string |
| `RAZORPAY_KEY_ID` | `rzp_test_...` |
| `RAZORPAY_KEY_SECRET` | your test secret |
| `NGO_NAME` | your NGO's name |
| `DJANGO_SUPERUSER_USERNAME` | `admin` |
| `DJANGO_SUPERUSER_EMAIL` | your email |
| `DJANGO_SUPERUSER_PASSWORD` | a strong password |

4. Click **Create Web Service**. After the build finishes, your site is live at `https://<name>.onrender.com`.

Note: on the free plan the site sleeps after 15 minutes without visitors and takes about a minute to wake up. Open it a few minutes before your demo.

### Updating the live site
Just `git add . && git commit -m "..." && git push` — Render redeploys automatically.

---

## How the payment works (for your viva)
1. Donor fills the form → a `Donation` row is saved with status **created**.
2. Server asks Razorpay to create an **order** for that amount (`payments.create_order`).
3. Razorpay Checkout popup opens in the browser; donor pays.
4. Razorpay gives the browser `payment_id`, `order_id` and a **signature**, which are posted to `/payment/verify/`.
5. Server recomputes `HMAC-SHA256(order_id + "|" + payment_id, key_secret)`. If it matches the signature, the donation becomes **paid** and a receipt number like `NGO-2026-00012` is generated. Otherwise it's marked **failed**.

Because the secret key never leaves the server, a user can't fake a successful payment from the browser.

## Going live (later, for a real NGO)
Switching to live keys requires the NGO to complete Razorpay KYC (registration certificate, PAN, bank account). Then replace the two `RAZORPAY_*` variables with live keys — no code change needed.

## Ideas for future scope
- Email the receipt automatically to the donor
- Razorpay webhooks as a backup confirmation
- 80G tax-exemption receipts (donor PAN)
- Expense tracking to show how funds were used
- Charts on the dashboard
