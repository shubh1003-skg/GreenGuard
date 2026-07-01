<div align="center">

<img src="static/images/logo.jpeg" alt="GreenGuard Logo" width="120">

# 🌿 GreenGuard

**Protecting Nature, Empowering People.**

*An AI-powered environmental complaint management platform.*

</div>

---

## 📖 Overview

GreenGuard lets citizens report environmental and public issues — illegal tree cutting,
garbage dumping, pollution, water leakage, road damage, injured animals, wildlife threats,
and more — directly to authorities, with photo evidence, GPS-pinned locations, and
AI-assisted triage (powered by Google's Gemini).

Citizens get a personal dashboard to track every report from submission to resolution.
Admins get a full management console with search/filter tools, status workflows, user
management, and analytics dashboards (charts + a city-wide complaint heatmap).

## ✨ Features

**For Citizens**
- Email/password registration & login with hashed passwords and secure sessions
- Report issues with title, category, description, photo, and a pinned map location
- **AI Analysis** — upload a photo and Gemini suggests the category, drafts a description, and recommends a priority level before you submit
- Track every complaint through a visual status timeline (Pending → Under Review → In Progress → Resolved/Rejected)
- Personal analytics (category breakdown chart, environmental impact score)
- Editable profile with profile picture (stored on Cloudinary)

**For Admins**
- Dedicated admin login, fully separated from citizen accounts
- Search, filter (by status/category/priority), and paginate all complaints
- Update complaint status with a note (creates a permanent timeline entry)
- Delete complaints (also removes the associated Cloudinary image)
- User management — search users, view their stats, activate/deactivate accounts
- Analytics dashboard — category pie chart, status bar chart, 30-day trend line, resolution rate
- City-wide complaint heatmap (Leaflet.heat) weighted by priority

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3 (custom design system, glassmorphism), vanilla JavaScript |
| Backend | Python 3, Flask (application factory pattern, Blueprints) |
| Database | MongoDB Atlas (via PyMongo, no ORM) |
| Auth | Flask-Login, Werkzeug password hashing, server-side sessions |
| File Storage | Cloudinary |
| Maps | Leaflet.js + Leaflet.heat |
| AI | Google Gemini API (`google-generativeai`) |
| Charts | Chart.js |
| Deployment | Render (backend), optionally Netlify for a static landing mirror |

## 📁 Project Structure

```
greenguard/
├── app.py                      # Application factory & entry point
├── config.py                   # Environment-driven configuration
├── requirements.txt
├── .env.example                # Template for required environment variables
├── .gitignore
├── models/
│   ├── db.py                   # MongoDB connection + index setup
│   ├── user.py                 # User/Admin schema, validation, CRUD
│   └── complaint.py            # Complaint schema, validation, CRUD, analytics queries
├── routes/
│   ├── main.py                 # Landing, About Project, About Developer, Contact
│   ├── auth.py                 # Register, login, logout, admin login
│   ├── dashboard.py             # User dashboard, report issue, AI endpoint, profile
│   └── admin.py                 # Admin dashboard, complaint/user management, analytics
├── utils/
│   ├── file_validation.py      # Secure image upload validation
│   ├── cloud_storage.py        # Cloudinary upload/delete wrapper
│   ├── ai_analysis.py          # Gemini image analysis integration
│   ├── decorators.py           # @admin_required / @user_required
│   └── seed_admin.py           # One-time CLI script to create the first admin
├── templates/                   # Jinja2 templates (landing, auth, dashboard, admin)
├── static/
│   ├── css/                    # Modular stylesheets per page/section
│   ├── js/                     # Vanilla JS (maps, report form, charts, heatmap)
│   ├── images/logo.jpeg        # GreenGuard brand logo
│   └── uploads/                # Local fallback folder (production uses Cloudinary)
└── README.md
```

## 🚀 Getting Started

### 1. Clone & install

```bash
git clone <your-repo-url>
cd greenguard
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in every value — see the setup guides below for each service.

### 3. MongoDB Atlas setup

1. Create a free cluster at [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas).
2. Under **Database Access**, create a user with a strong password.
3. Under **Network Access**, allow your IP (or `0.0.0.0/0` for development only).
4. Click **Connect → Drivers → Python**, copy the connection string into `MONGO_URI` in `.env`.
5. Replace `<username>` and `<password>` in the string with your real credentials.

The app automatically creates the `users`, `complaints`, and `admins` collections
(and their indexes) the first time it runs — no manual schema setup needed.

### 4. Cloudinary setup

1. Sign up free at [cloudinary.com](https://cloudinary.com).
2. From your Dashboard home page, copy **Cloud Name**, **API Key**, and **API Secret**.
3. Paste them into `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` in `.env`.

### 5. Gemini AI setup

1. Go to [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey).
2. Create an API key (free tier available).
3. Paste it into `GEMINI_API_KEY` in `.env`.

> Without a Gemini key, the app still works — the "Analyze Image" feature will
> gracefully fall back to a manual-entry message instead of crashing.

### 6. Create your first admin account

```bash
python -m utils.seed_admin
```

You'll be prompted for the `ADMIN_SETUP_KEY` you set in `.env` as a confirmation step.
This creates exactly one admin using `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env`.

### 7. Run the app

```bash
python app.py
```

Visit `http://localhost:5000` — citizen signup is at `/register`, admin login is at `/admin/login`.

## 🌐 Deployment Guide

### Deploying the Flask app to Render

1. Push your code to a GitHub repository (`.env` is gitignored — never commit it).
2. On [render.com](https://render.com), click **New → Web Service** and connect your repo.
3. Set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Under **Environment**, add every variable from your `.env` file individually.
5. Deploy. Render will give you a live URL (e.g. `https://greenguard.onrender.com`).
6. Run the admin seed script once via Render's **Shell** tab: `python -m utils.seed_admin`.

### Optional: Netlify static mirror

This is a server-rendered Flask app, so Netlify isn't used to host the app itself —
it's only useful if you later split off a fully static marketing page. For the full
GreenGuard experience, Render (or any host that runs a Python WSGI app) is required.

## 🔒 Security Notes

- Passwords are hashed with Werkzeug's `generate_password_hash` (PBKDF2) — never stored in plaintext.
- All uploaded images are validated by extension **and** by actually decoding them with Pillow, rejecting disguised non-image files.
- Admin accounts cannot be created through any public route — only via the gated CLI script.
- Session cookies are `HttpOnly` and `SameSite=Lax`; set `SESSION_COOKIE_SECURE=True` automatically in production config.
- All database writes use parameterized PyMongo queries — no string-built queries, no injection surface.
- Profile updates use field whitelisting to prevent mass-assignment vulnerabilities.

## 🧭 Future Improvements

- Email notifications (SendGrid/Mailgun) for status changes
- NGO / municipal authority partner role with scoped permissions
- Native mobile app
- Gamified community leaderboard
- Multi-language support
- Rate limiting on the AI analysis endpoint

## 👤 Developer

**Shubham Kumar Gaur**
Computer Science Engineering student — Full Stack Development, AI, and Data Analytics.

- Instagram: [@shubham_gaur__.__](https://www.instagram.com/shubham_gaur__.__?igsh=b2pwYmdnaGk4c245)
- LinkedIn: [shubham-gaur-4081b432a](https://www.linkedin.com/in/shubham-gaur-4081b432a?utm_source=share_via&utm_content=profile&utm_medium=member_android)

---

© 2026 GreenGuard. All Rights Reserved. Built and Developed by **Shubham Kumar Gaur**.
