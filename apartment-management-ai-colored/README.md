
# AI-Powered Apartment Management Website (Colorful Edition)

Flask + SQLite + **AI FAQ (TF‑IDF)** + **Sentiment Analysis (VADER)** + QR Visitors + Tickets + Announcements + Analytics.

## Features
- 🤖 **AI Chatbot**: regex intents + TF‑IDF FAQ matching (no external API keys)
- 🔧 **Maintenance Tickets**: status tracking + optional photo upload
- 🎫 **Visitor Pass**: QR code generation
- 📢 **Announcements/Events**
- ⭐ **Feedback + Sentiment** (VADER)
- 📈 **Analytics**: Chart.js for sentiment & ratings
- 🎨 **Colorful UI**: modern, glassy dark theme

## Quick Start
```bash
python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# Windows (cmd): .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
python init_db.py
python app.py
```
Open `http://127.0.0.1:5000/`

> Windows tip: keep the project **outside OneDrive**, e.g. `C:\training\apartment-management-ai-colored`
