# OctaCat Buddy 🤖

A personal life tracker Telegram bot that saves your notes, ideas, tasks, and achievements to GitHub, with automatic weekly reports every Sunday!

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## ✨ Features

- **Notes & Ideas** - Save quick notes, ideas, and links
- **Journal** - Daily journal entries organized by month
- **Reels** - Save reel URLs with titles
- **Photos** - Upload photos to GitHub
- **Task Tracking** - Start/end tasks with time tracking
- **Achievements** - Track weekly achievements
- **📅 Weekly Report** - Automatic Sunday 9AM report to Telegram

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/OctaCat-Buddy.git
cd OctaCat-Buddy
pip install -r requirements.txt
```

### 2. Setup Telegram Bot

1. Open Telegram → Search @BotFather
2. Send `/newbot` to create a new bot
3. Copy your **Bot Token** (looks like `123456789:ABCdefGHI...`)

### 3. Get Your Telegram User ID

1. Open Telegram → Search @userinfobot
2. Send any message
3. Copy your **ID** (a number like `123456789`)

### 4. Setup GitHub

1. Create a new GitHub repository (public or private)
2. Create a **Personal Access Token**:
   - Go to: https://github.com/settings/tokens
   - Click "Generate new token (classic)"
   - Name: `OctaCat-Buddy`
   - Select: `repo` scope
   - Copy the token

### 5. Configure

```bash
cp example.env .env
nano .env
```

Fill in your `.env` file:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
GITHUB_TOKEN=your_github_token_here
GITHUB_USERNAME=your_github_username
GITHUB_REPO=your_repo_name
ALLOWED_USER_IDS=123456789
```

### 6. Run Locally

```bash
python telegram_github_bot.py
```

### 7. Deploy to Railway (Recommended)

1. Go to: https://railway.app
2. Sign up and create a new project
3. Connect your GitHub and select the repo
4. Add the same environment variables in Railway
5. Deploy!

## 📱 Commands

| Command | Description |
|---------|-------------|
| `/start` | Show bot menu |
| `/status` | Check connection & streak |
| `/note <text>` | Save a note |
| `/idea <text>` | Save an idea |
| `/link <url>` | Save a link |
| `/journal <text>` | Add journal entry |
| `/reel <title>` | Save reel (then send URL) |
| Send photo | Save photo to GitHub |
| `/start_task <name>` | Start a task |
| `/end_task` | End current task |
| `/tasks` | Show task status |
| `/achievement <text>` | Add achievement |
| `/report` | Get weekly report now |

## ⏰ Auto Report

Every **Sunday at 9AM**, the bot automatically sends a weekly report with:
- Current streak
- Journal entries count
- Tasks completed
- Achievements

## 📁 Folder Structure

```
├── telegram_github_bot.py   # Main bot code
├── requirements.txt          # Python dependencies
├── example.env              # Environment template
├── README.md                # This file
├── notes/                   # Your saved notes
├── ideas/                   # Your saved ideas
├── links/                   # Your saved links
├── journal/                 # Monthly journal files
├── reels/                   # Saved reel URLs
├── photos/                  # Uploaded photos
├── tasks/                   # Task logs
├── achievements/           # Weekly achievements
└── data.json               # Your tracking data
```

## 🛠️ Customization

### Change Report Time

Edit `telegram_github_bot.py` line 320:

```python
# Sunday at 9AM (default)
trigger = CronTrigger(day_of_week=6, hour=9, minute=0)

# To change to Saturday 6PM:
trigger = CronTrigger(day_of_week=5, hour=18, minute=0)
```

Day numbers: 0=Monday, 6=Sunday

### Add More Users

In `.env`:

```env
ALLOWED_USER_IDS=123456789,987654321,111222333
```

## 🔧 Troubleshooting

### Bot not responding?
- Check your `.env` file has correct tokens
- Make sure GitHub token has `repo` scope

### GitHub API errors?
- Your token might be expired
- Check your repository exists and name is correct

### Deploy issues on Railway?
- Ensure all environment variables are set
- Check Railway logs in dashboard

## 📜 License

MIT License - Feel free to use and modify!

## 🤝 Contributing

1. Fork the repo
2. Create your branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

---

**Made with ❤️ for personal productivity**