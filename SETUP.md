# SETUP & GITHUB GUIDE — PlaceAI

==================================================
  HOW TO RUN THIS PROJECT
==================================================

STEP 1 — Install Python
  Download from: https://python.org/downloads
  During install: CHECK "Add Python to PATH"
  Verify: open terminal and type:  python --version

STEP 2 — Install Flask
  Open terminal/command prompt, type:
    pip install flask

STEP 3 — Run the project
  Open terminal INSIDE the smart_placement folder
  Type:
    python app.py

STEP 4 — Open browser
  Go to:  http://127.0.0.1:5000

STEP 5 — Login
  Username: admin
  Password: admin

==================================================
  HOW TO POST ON GITHUB
==================================================

STEP 1 — Create GitHub account
  Go to: https://github.com
  Click Sign Up (free)

STEP 2 — Create new repository
  Click + (top right) → New repository
  Repository name: smart-placement-ai
  Description: AI-powered campus placement platform
  Choose: Public
  Click: Create repository

STEP 3 — Install Git on your computer
  Download from: https://git-scm.com
  Install with all default settings
  Restart your terminal after install

STEP 4 — Open terminal inside smart_placement folder
  Windows: Right click inside folder → Open in Terminal
  Mac/Linux: cd path/to/smart_placement

STEP 5 — Run these commands ONE BY ONE

  git init
  git add .
  git commit -m "Initial commit - PlaceAI Campus Placement"
  git branch -M main
  git remote add origin https://github.com/YOUR_USERNAME/smart-placement-ai.git
  git push -u origin main

  NOTE: Replace YOUR_USERNAME with your actual GitHub username

STEP 6 — GitHub will ask for login
  Username: your GitHub username
  Password: use a Personal Access Token (NOT your password)
    To get token: GitHub → Settings → Developer settings
    → Personal access tokens → Tokens (classic) → Generate new token
    → Check "repo" → Generate → Copy the token → paste as password

STEP 7 — Done!
  Your project is live at:
  https://github.com/YOUR_USERNAME/smart-placement-ai

==================================================
  HOW TO UPDATE AFTER CHANGES
==================================================

  git add .
  git commit -m "describe what you changed"
  git push

==================================================
  WHAT NOT TO UPLOAD (already in .gitignore)
==================================================

  placement.db     — contains your student data
  __pycache__/     — Python cache files
  .env             — secret keys
  venv/            — virtual environment

==================================================
