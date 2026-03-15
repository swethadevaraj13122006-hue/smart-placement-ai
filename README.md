# 🎓 PlaceAI — Smart Campus Placement Automation

> AI-powered campus placement intelligence platform. Automatically finds the best students for every company using a composite AI scoring engine.

![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square&logo=flask)
![SQLite](https://img.shields.io/badge/Database-SQLite-orange?style=flat-square&logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI Score Engine** | Computes placement score from 12+ parameters per student |
| 🏆 **Auto Ranking** | Students ranked overall and per department automatically |
| 🎯 **Company Matching** | AI matches best students to company requirements |
| 📊 **Analytics Dashboard** | Department-wise scores and skill distribution |
| 📧 **Email Notifications** | Send shortlist, welcome, and bulk emails via Gmail SMTP |
| 🔐 **Login System** | Role-based login — Admin and Coordinator |
| 💾 **Permanent Database** | SQLite DB persists all data between restarts |
| 📱 **Responsive UI** | Works on desktop and mobile |

---

## 🚀 Quick Start — Run in 3 Steps

### Step 1 — Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/smart-placement-ai.git
cd smart-placement-ai
```

### Step 2 — Install dependencies
```bash
pip install flask
```

### Step 3 — Run the app
```bash
python app.py
```

### Step 4 — Open in browser
```
http://127.0.0.1:5000
```

The database `placement.db` is created automatically on first run. All your data persists between restarts.

---

## 🔑 Default Login Credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin` |
| Coordinator | `coordinator` | `coordinator` |

---

## 📁 Project Structure

```
smart-placement-ai/
├── app.py                  ← Flask entry point — run this file
├── api.py                  ← REST API + AI Score Engine + Email + Auth
├── requirements.txt        ← Only needs: flask
├── .gitignore              ← Excludes database and cache files
├── README.md               ← This file
├── templates/
│   └── index.html          ← Complete single-page frontend UI
└── static/
    └── css/
        └── style.css       ← Professional CSS styling
```

> `placement.db` is created automatically at runtime and is excluded from Git by `.gitignore`

---

## 🤖 AI Score Formula (0–100%)

| Parameter | Weight |
|---|---|
| CGPA ÷ 10 | 30 pts |
| 10th + 12th average | 10 pts |
| Internships × 5 (max 15) | 15 pts |
| Projects × 3 (max 12) | 12 pts |
| Certifications × 2 (max 8) | 8 pts |
| Communication skill | 10 pts |
| Problem solving skill | 10 pts |
| Skill count × 0.5 (max 5) | 5 pts |
| Backlog penalty | −2 per backlog |

---

## 🔌 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/login` | Login |
| GET | `/api/students` | List students |
| POST | `/api/students` | Register student + AI score |
| DELETE | `/api/students/<id>` | Delete student |
| GET | `/api/companies` | List companies |
| POST | `/api/companies` | Register company |
| GET | `/api/match` | AI match students to company |
| GET | `/api/top-students` | Top ranked students |
| GET | `/api/analytics` | Department + skill analytics |
| GET | `/api/stats` | Platform stats |
| POST | `/api/email/settings` | Save email config |
| POST | `/api/email/test` | Send test email |
| POST | `/api/email/send-shortlist` | Email matched students |
| POST | `/api/email/send-custom` | Send bulk email |

---

## 📧 Email Setup (Gmail)

1. Sign In → Click **📧 Email** in navbar → Settings tab
2. Enter your Gmail address
3. Password = **Gmail App Password** (Google Account → Security → 2-Step Verification → App passwords)
4. Click **Save Settings** → **Send Test Email**

---

## 🛠 Tech Stack

- **Backend:** Python 3, Flask
- **Database:** SQLite (permanent, no setup needed)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Email:** Python smtplib + Gmail SMTP
- **Auth:** SHA-256 password hashing

---

## 📦 Installation Requirements

```
flask
```

Only **one** Python package needed. Python 3.8+ required.

---

## 🔄 Push Updates to GitHub

After making any changes:

```bash
git add .
git commit -m "your description here"
git push
```

---

## 📄 License

MIT License — free to use, modify and distribute.

---

Built with ❤️ for campus placement cells.
