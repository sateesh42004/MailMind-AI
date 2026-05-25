# MailMind AI 🧠📧

> **MailMind AI** is an intelligent, fully-automated email assistant that reads, classifies, summarizes, and manages your Gmail inbox using **Google's Gemini 2.0 AI**. Never miss an important internship, job, or interview update again, while automatically filtering out spam and irrelevant promotions. Get instant alerts straight to your **Telegram** and easily manage your inbox from a beautiful dark-mode web dashboard.

---

## ✨ Why MailMind AI? (Key Features)

- 🤖 **Gemini 2.0 Powered Intelligence** — Automatically reads every incoming email, classifies it into predefined categories (Job, Internship, Alert, Spam, etc.), and generates a concise, human-readable summary.
- 📨 **Instant Telegram Notifications** — Receive real-time push notifications on Telegram for critical emails, complete with AI summaries so you don't even have to open the app.
- 🔍 **Semantic Email Search** — Search your emails using natural language. Under the hood, MailMind uses AI embeddings to find emails based on meaning, not just exact keyword matches.
- 📄 **Smart Resume Matching** — Received a job description? MailMind AI can automatically compare the job details against your resume and tell you how good of a match you are!
- ⚡ **Direct Inbox Actions** — Archive, delete, or mark emails as read directly from the MailMind Dashboard. Changes reflect instantly in your Gmail inbox.
- 🔄 **Multi-Account Support** — Monitor multiple Gmail accounts simultaneously.
- ⏰ **Background Auto-Polling** — Runs silently in the background (using APScheduler) and checks your inbox every 5 minutes.
- 📊 **Beautiful Web Dashboard** — A sleek, dark-themed responsive frontend to browse processed emails, view system statistics, and trigger manual actions.

---

## 🛠️ Technology Stack

**Backend:**
- **Python 3.10+**
- **FastAPI** — High-performance API framework.
- **SQLite & SQLModel** — Lightweight, robust database for storing email records and metadata.
- **APScheduler** — Asynchronous task scheduling for background polling.
- **Google API Client** — For seamless, secure Gmail OAuth2 integration.
- **Google Generative AI SDK** — Accessing Gemini models for summarization and search.
- **Telegram Bot API** — Push notifications.

**Frontend:**
- **Vanilla HTML5, CSS3, JavaScript**
- **Responsive Dark Theme** tailored for developer comfort.

---

## 🚀 Installation & Quick Start

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/Email_summariser.git
cd Email_summariser
```

### Step 2: Install Dependencies

Ensure you have Python 3.10+ installed.

```bash
pip install -r requirements.txt
```

### Step 3: Set up Environment Variables

Create your `.env` file from the provided template:

```bash
cp .env.example .env
```

Edit the `.env` file and fill in the required keys:

```ini
# .env file
GEMINI_API_KEY=your_gemini_api_key_here
GMAIL_CREDENTIALS_PATH=credentials/credentials.json
GMAIL_TOKEN_PATH=credentials/token.json
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
POLL_INTERVAL_MINUTES=5
MAX_EMAILS_PER_POLL=20
DATABASE_PATH=mailmind.db
```

### Step 4: Add Gmail OAuth Credentials

1. Go to the [Google Cloud Console](https://console.cloud.google.com).
2. Create a new project and enable the **Gmail API**.
3. Go to **Credentials** -> Create Credentials -> **OAuth Client ID** (Type: Desktop App).
4. Download the JSON file, rename it to `credentials.json`, and place it in the `credentials/` folder.
5. In the **OAuth consent screen**, add your email address as a Test User.

### Step 5: Telegram Bot Setup

1. Message **@BotFather** on Telegram and send `/newbot`.
2. Follow the prompts to get your **Bot Token**.
3. Send a message to your new bot.
4. Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` to find your `chat_id`.
5. Add both to your `.env` file.

### Step 6: Authenticate Your Account

Run the initial authentication script to grant MailMind access to your inbox:

```bash
python add_account.py
```
*This will open a browser window for you to log in to Google. Your credentials are saved locally and securely in `token.json`.*

### Step 7: Run the Application

You can use the provided batch script to start the backend:

```bash
run_mailmind.bat
# OR manually:
# cd backend && uvicorn main:app --reload --port 8000
```

### Step 8: Open the Dashboard

Open `frontend/index.html` in your browser, or if serving the frontend, navigate to `http://localhost:8000/app` (if configured in FastAPI static files).

---

## 📁 Extreme Detail: Project Structure

MailMind has been heavily refactored into a scalable, enterprise-grade architecture. Here is what every file does:

```text
Email_summariser/
│
├── backend/                        # The Core Brain of MailMind
│   ├── api/
│   │   └── routes.py               # Defines all FastAPI endpoints (Search, Resume match, Actions)
│   ├── database/
│   │   ├── db.py                   # SQLite connection and SQLModel engine setup
│   │   └── mailmind.db             # The local database storing parsed emails & summaries
│   ├── models/
│   │   └── email.py                # Pydantic & SQLModel schemas for data validation
│   ├── scheduler/
│   │   └── tasks.py                # APScheduler logic for the 5-minute auto-polling loop
│   ├── services/                   # Business Logic Layer
│   │   ├── ai.py                   # Connects to Gemini for Email summarization and classification
│   │   ├── crud.py                 # Database operations (Create, Read, Update, Delete)
│   │   ├── gmail.py                # Interacts with Gmail API (fetch, read, archive, delete)
│   │   ├── resume.py               # AI feature: Matches job description emails against a resume
│   │   ├── search.py               # AI feature: Semantic search engine over email database
│   │   └── telegram.py             # Sends formatted push notifications to Telegram
│   ├── utils/
│   │   ├── config.py               # Loads and validates environment variables securely
│   │   └── logger.py               # Centralized logging configuration
│   └── main.py                     # FastAPI application entry point & lifecycle manager
│
├── frontend/                       # The Web Dashboard
│   ├── index.html                  # Beautiful dark-mode UI
│   ├── style.css                   # Custom CSS styling
│   ├── app.js                      # API integration logic to fetch emails & stats
│   ├── css/ & js/ & assets/        # Additional UI assets
│
├── credentials/                    # Ignored by git for security
│   ├── credentials.json            # Google Cloud Client ID secrets
│   └── token.json                  # Generated OAuth tokens
│
├── logs/                           # System logs
│   └── mailmind.log                # Debug and operation logs generated by backend/utils/logger.py
│
├── add_account.py                  # Helper script to link new Gmail accounts easily
├── gmail_auth.py                   # Core OAuth flow logic used by add_account
├── requirements.txt                # Python package dependencies
├── .env.example                    # Template for environment variables
├── start.bat & run_mailmind.bat    # Windows scripts for quick startup
└── README.md                       # This extremely detailed documentation file
```

---

## 🔌 API Endpoints Reference

MailMind is completely decoupled. The FastAPI backend exposes the following RESTful routes under `/api`:

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/emails` | Fetch processed emails. Supports pagination (`?skip=0&limit=50`) and category filters (`?category=job`). |
| **GET** | `/api/stats` | Returns system statistics for dashboard widgets. |
| **POST** | `/api/trigger` | Manually triggers a background email polling cycle immediately. |
| **POST** | `/api/search` | Performs a semantic AI search across emails. (Payload: `{"query": "interviews next week"}`) |
| **POST** | `/api/match_resume` | Evaluates a job description against your resume text. |
| **POST** | `/api/actions/{action}/{id}` | Perform direct Gmail actions. `action` can be `archive`, `delete`, or `read`. |

---

## 🔒 Security & Privacy First

1. **Local Only:** Emails are fetched, processed, and stored entirely on your local machine. No third-party servers (other than Google's Gemini API) process your data.
2. **OAuth2 Standards:** We **never** ask for your Gmail password. MailMind uses standard Google OAuth2. You can revoke access anytime from your Google Account settings.
3. **Environment Secrets:** Tokens and API keys are strictly kept out of version control (`.gitignore` covers `.env` and `credentials/`).

---

## 🤝 Contributing

Contributions are what make the open source community such an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.

---
*Built with ❤️ for productive developers who hate inbox clutter.*
