#!/usr/bin/env python3
"""
OctaCat Buddy - Personal Life Tracker Bot
A Telegram bot that saves notes, tasks, achievements to GitHub with weekly reports.

Setup: See README.md
"""

import os
import json
import base64
import logging
import asyncio
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes,
)
import requests
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============================================
# CONFIGURATION (from environment variables)
# ============================================

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
GITHUB_USERNAME = os.getenv('GITHUB_USERNAME')
GITHUB_REPO = os.getenv('GITHUB_REPO')
ALLOWED_USER_IDS = [x.strip() for x in os.getenv('ALLOWED_USER_IDS', '').split(',')]

# GitHub API
GITHUB_API = f'https://api.github.com/repos/{GITHUB_USERNAME}/{GITHUB_REPO}'
HEADERS = {
    'Authorization': f'token {GITHUB_TOKEN}',
    'Accept': 'application/vnd.github.v3+json'
}

# Scheduler for Sunday report
scheduler = BackgroundScheduler()

# ============================================
# GITHUB HELPER FUNCTIONS
# ============================================

def gh_get_sha(path):
    """Get file SHA for updating existing files"""
    r = requests.get(f'{GITHUB_API}/contents/{path}', headers=HEADERS)
    return r.json().get('sha') if r.status_code == 200 else None

def gh_commit(path, content, message, binary=False):
    """Commit a file to GitHub"""
    encoded = base64.b64encode(content if binary else content.encode()).decode()
    data = {'message': message, 'content': encoded, 'branch': 'main'}
    sha = gh_get_sha(path)
    if sha:
        data['sha'] = sha
    r = requests.put(f'{GITHUB_API}/contents/{path}', headers=HEADERS, json=data)
    if r.status_code in [200, 201]:
        return True, r.json()['content']['html_url']
    return False, r.text

def gh_get_content(path):
    """Get file content from GitHub"""
    r = requests.get(f'{GITHUB_API}/contents/{path}', headers=HEADERS)
    if r.status_code == 200:
        return base64.b64decode(r.json()['content']).decode('utf-8')
    return None

# ============================================
# DATA.JSON UPDATER
# ============================================

def update_data_json(key, value):
    """Update data.json with latest activity"""
    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    data[key] = value
    data['last_updated'] = datetime.now().isoformat()

    # Update streak
    today = datetime.now().strftime('%Y-%m-%d')
    dates = data.get('active_dates', [])
    if today not in dates:
        dates.append(today)
    data['active_dates'] = dates
    data['current_streak'] = calculate_streak(dates)

    gh_commit('data.json', json.dumps(data, indent=2), f'Update data.json [{key}]')
    return data

def calculate_streak(dates):
    """Calculate current streak from active dates"""
    if not dates:
        return 0
    sorted_dates = sorted(dates, reverse=True)
    streak = 1
    for i in range(1, len(sorted_dates)):
        d1 = datetime.strptime(sorted_dates[i-1], '%Y-%m-%d')
        d2 = datetime.strptime(sorted_dates[i], '%Y-%m-%d')
        if (d1 - d2).days == 1:
            streak += 1
        else:
            break
    return streak

# ============================================
# AUTH CHECK
# ============================================

def is_allowed(update: Update):
    """Check if user is allowed to use bot"""
    return str(update.effective_user.id) in ALLOWED_USER_IDS

# ============================================
# KEYBOARD MENU
# ============================================

def get_main_menu():
    """Get the keyboard menu with all commands"""
    keyboard = [
        [KeyboardButton("/status"), KeyboardButton("/tasks")],
        [KeyboardButton("/note "), KeyboardButton("/idea "), KeyboardButton("/link ")],
        [KeyboardButton("/journal "), KeyboardButton("/reel ")],
        [KeyboardButton("/start_task "), KeyboardButton("/end_task"), KeyboardButton("/achievement ")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, selective=True)

# ============================================
# TELEGRAM COMMAND HANDLERS
# ============================================

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show welcome message and menu"""
    text = """
🤖 *OctaCat Buddy*

Your personal life tracker!

*Commands:*
/status - Check streak & connection
/note <text> - Save a note
/idea <text> - Save an idea
/link <url> - Save a link
/journal <text> - Add to journal
/reel <title> - Save reel (then send URL)
Send photo - Upload to GitHub

*Task Tracking:*
/start_task <name> - Start a task
/end_task - End current task
/tasks - Show task status
/achievement <text> - Add achievement

*Reports:*
/report - Get weekly report now
Sunday 9AM - Auto weekly report
"""
    await update.message.reply_text(text, parse_mode='Markdown', reply_markup=get_main_menu())

async def status_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show bot status and streak"""
    if not is_allowed(update): return

    try:
        r = requests.get(GITHUB_API, headers=HEADERS)
        gh = "✅ Connected" if r.status_code == 200 else "❌ Failed"
    except:
        gh = "❌ Error"

    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    streak = data.get('current_streak', 0)
    last = data.get('last_updated', 'Never')

    await update.message.reply_text(
        f"*Status*\n\nGitHub: {gh}\nStreak: {streak} days\nLast update: {last}",
        parse_mode='Markdown'
    )

# ----- Notes, Ideas, Links -----

async def note_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Save a note"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /note your text here")
        return

    text = ' '.join(ctx.args)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = f'notes/{ts}.md'
    content = f"# Note\n**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n{text}"

    ok, url = gh_commit(path, content, f'Note: {text[:40]}')
    update_data_json('last_note', text[:100])

    if ok:
        await update.message.reply_text(f"✅ Note saved!\n[View]({url})", parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Failed to save note.")

async def idea_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Save an idea"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /idea your idea here")
        return

    text = ' '.join(ctx.args)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = f'ideas/{ts}.md'
    content = f"# Idea\n**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n{text}"

    ok, url = gh_commit(path, content, f'Idea: {text[:40]}')
    update_data_json('last_idea', text[:100])

    if ok:
        await update.message.reply_text(f"✅ Idea saved!\n[View]({url})", parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Failed to save idea.")

async def link_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Save a link"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /link https://example.com")
        return

    url_text = ' '.join(ctx.args)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = f'links/{ts}.md'
    content = f"# Link\n**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n{url_text}"

    ok, url = gh_commit(path, content, f'Link: {url_text[:40]}')
    update_data_json('last_link', url_text[:100])

    if ok:
        await update.message.reply_text(f"✅ Link saved!\n[View]({url})", parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Failed to save link.")

# ----- Journal -----

async def journal_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Add journal entry"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /journal your thoughts here")
        return

    text = ' '.join(ctx.args)
    now = datetime.now()
    month_file = f'journal/{now.strftime("%Y-%m")}.md'

    existing = gh_get_content(month_file) or f"# Journal - {now.strftime('%B %Y')}\n\n"
    entry = f"\n## {now.strftime('%d %b %Y, %H:%M')}\n{text}\n"
    updated = existing + entry

    ok, url = gh_commit(month_file, updated, f'Journal: {now.strftime("%Y-%m-%d")}')

    # Update count
    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    count = data.get('journal_count', 0) + 1
    update_data_json('journal_count', count)

    if ok:
        await update.message.reply_text(f"✅ Journal entry saved!\n[View]({url})", parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Failed to save journal.")

# ----- Reels -----

async def reel_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Save a reel (expects URL next)"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /reel Title\nThen send the URL")
        return

    title = ' '.join(ctx.args)
    ctx.user_data['reel_title'] = title
    ctx.user_data['waiting_for_reel_url'] = True
    await update.message.reply_text(f"Title: {title}\n\nNow send the reel URL")

# ----- Photos -----

async def handle_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle photo uploads"""
    if not is_allowed(update): return

    photo = update.message.photo[-1]
    file = await ctx.bot.get_file(photo.file_id)
    photo_bytes = await file.download_as_bytearray()

    caption = update.message.caption or ""
    ctx.user_data['pending_photo'] = bytes(photo_bytes)
    ctx.user_data['pending_caption'] = caption

    if caption:
        await save_photo(update, ctx, caption)
    else:
        await update.message.reply_text("Photo received! Send a title for it")
        ctx.user_data['waiting_for_photo_title'] = True

async def save_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE, title: str):
    """Save photo to GitHub"""
    photo_bytes = ctx.user_data.get('pending_photo')
    if not photo_bytes:
        return

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_title = title.replace(' ', '_').lower()[:40]
    path = f'photos/{safe_title}_{ts}.jpg'

    ok, url = gh_commit(path, photo_bytes, f'Photo: {title}', binary=True)
    update_data_json('last_photo', title)

    ctx.user_data.pop('pending_photo', None)
    ctx.user_data.pop('waiting_for_photo_title', None)

    if ok:
        await update.message.reply_text(f"✅ Photo saved as {title}!\n[View]({url})", parse_mode='Markdown')
    else:
        await update.message.reply_text("❌ Failed to save photo.")

# ----- Text Handler -----

async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle text messages (reels, photo titles, or default to notes)"""
    if not is_allowed(update): return
    text = update.message.text

    # Waiting for photo title
    if ctx.user_data.get('waiting_for_photo_title'):
        await save_photo(update, ctx, text)
        return

    # Waiting for reel URL
    if ctx.user_data.get('waiting_for_reel_url'):
        title = ctx.user_data.pop('reel_title', 'untitled')
        ctx.user_data.pop('waiting_for_reel_url', None)

        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_title = title.replace(' ', '_').lower()[:40]
        path = f'reels/{safe_title}_{ts}.md'
        content = f"# {title}\n**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n**URL:** {text}\n"

        ok, url = gh_commit(path, content, f'Reel: {title}')
        update_data_json('last_reel', title)

        if ok:
            await update.message.reply_text(f"✅ Reel saved as {title}!\n[View]({url})", parse_mode='Markdown')
        else:
            await update.message.reply_text("❌ Failed to save reel.")
        return

    # Default: save as note
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = f'notes/{ts}.md'
    content = f"# Note\n**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n{text}"
    ok, url = gh_commit(path, content, f'Note: {text[:40]}')
    update_data_json('last_note', text[:100])

    if ok:
        await update.message.reply_text(f"✅ Saved as note!\n[View]({url})", parse_mode='Markdown')

# ============================================
# TASK TRACKING
# ============================================

async def start_task_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Start a task"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /start_task Task name")
        return

    task_name = ' '.join(ctx.args)
    now = datetime.now()

    # Save to tasks folder
    ts = now.strftime('%Y%m%d_%H%M%S')
    path = f'tasks/{ts}_start.md'
    content = f"# Task Started\n**Name:** {task_name}\n**Started:** {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
    gh_commit(path, content, f'Start task: {task_name}')

    # Store in user_data
    ctx.user_data['active_task'] = {
        'name': task_name,
        'start_time': now.isoformat()
    }

    # Update data.json
    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    data['active_task'] = task_name
    data['task_started_at'] = now.isoformat()
    gh_commit('data.json', json.dumps(data, indent=2), 'Update: task started')

    await update.message.reply_text(f"▶️ Task started: {task_name}")

async def end_task_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """End current task"""
    if not is_allowed(update): return

    active = ctx.user_data.get('active_task')
    if not active:
        await update.message.reply_text("No active task. Use /start_task first.")
        return

    if ctx.args:
        task_name = ' '.join(ctx.args)
        if task_name.lower() != active['name'].lower():
            await update.message.reply_text(f"Active task: {active['name']}\nUse /end_task")
            return
    else:
        task_name = active['name']

    now = datetime.now()
    start_time = datetime.fromisoformat(active['start_time'])
    duration = now - start_time
    duration_str = str(duration).split('.')[0]

    # Save completed task
    ts = now.strftime('%Y%m%d_%H%M%S')
    path = f'tasks/{ts}_completed.md'
    content = f"# Task Completed\n**Name:** {task_name}\n**Started:** {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n**Ended:** {now.strftime('%Y-%m-%d %H:%M:%S')}\n**Duration:** {duration_str}\n"
    gh_commit(path, content, f'Complete task: {task_name}')

    # Update data.json
    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    completed = data.get('completed_tasks', [])
    completed.append({
        'name': task_name,
        'started': active['start_time'],
        'ended': now.isoformat(),
        'duration': duration_str
    })
    data['completed_tasks'] = completed
    data['active_task'] = None
    data['task_started_at'] = None
    data['total_tasks_completed'] = len(completed)
    gh_commit('data.json', json.dumps(data, indent=2), 'Update: task completed')

    ctx.user_data['active_task'] = None
    await update.message.reply_text(f"✅ Task completed: {task_name}\n⏱️ Duration: {duration_str}")

async def tasks_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show task status"""
    if not is_allowed(update): return

    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}

    active = data.get('active_task', 'None')
    total = data.get('total_tasks_completed', 0)

    await update.message.reply_text(
        f"*Task Status*\n\nActive: {active}\nCompleted: {total} tasks",
        parse_mode='Markdown'
    )

# ----- Achievements -----

async def achievement_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Add an achievement"""
    if not is_allowed(update): return
    if not ctx.args:
        await update.message.reply_text("Usage: /achievement What you achieved")
        return

    text = ' '.join(ctx.args)
    now = datetime.now()
    week = now.isocalendar()[1]
    ts = now.strftime('%Y%m%d_%H%M%S')
    path = f'achievements/week_{week}.md'

    existing = gh_get_content(path) or f"# Achievements - Week {week}\n\n"
    entry = f"- **{now.strftime('%d %b')}:** {text}\n"
    updated = existing + entry

    ok, url = gh_commit(path, updated, f'Achievement: {text[:40]}')

    # Update count
    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}
    count = data.get('achievements_count', 0) + 1
    data['achievements_count'] = count
    data['last_achievement'] = text[:100]
    gh_commit('data.json', json.dumps(data, indent=2), 'Update: achievement added')

    if ok:
        await update.message.reply_text(f"🏆 Achievement saved!\n[View]({url})", parse_mode='Markdown')

# ============================================
# WEEKLY REPORT
# ============================================

async def send_sunday_report(bot):
    """Send weekly report every Sunday at 9AM"""
    try:
        raw = gh_get_content('data.json')
        data = json.loads(raw) if raw else {}

        now = datetime.now()
        week = now.isocalendar()[1]
        ach_path = f'achievements/week_{week}.md'
        achievements = gh_get_content(ach_path) or "No achievements this week"

        streak = data.get('current_streak', 0)
        journal_count = data.get('journal_count', 0)
        tasks_completed = data.get('total_tasks_completed', 0)
        achievements_count = data.get('achievements_count', 0)

        report = f"""
📅 *Weekly Report* - {now.strftime('%d %b %Y')}

🔥 Streak: {streak} days

📝 Journal: {journal_count} entries
✅ Tasks: {tasks_completed} completed
🏆 Achievements: {achievements_count} saved

*Week {week} Achievements:*
{achievements}
"""
        for user_id in ALLOWED_USER_IDS:
            try:
                await bot.send_message(chat_id=int(user_id), text=report, parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Failed to send report to {user_id}: {e}")

        logger.info("Sunday report sent!")
    except Exception as e:
        logger.error(f"Error sending Sunday report: {e}")

def start_scheduler(bot):
    """Start the Sunday 9AM scheduler"""
    # day_of_week=6 means Sunday (0=Mon, 6=Sun)
    trigger = CronTrigger(day_of_week=6, hour=9, minute=0)
    scheduler.add_job(lambda: asyncio.run(send_sunday_report(bot)), trigger, id='sunday_report')
    scheduler.start()
    logger.info("Scheduler started - Sunday report at 9AM")

# ----- Manual Report Command -----

async def report_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Get weekly report manually"""
    if not is_allowed(update): return

    raw = gh_get_content('data.json')
    data = json.loads(raw) if raw else {}

    now = datetime.now()
    week = now.isocalendar()[1]
    ach_path = f'achievements/week_{week}.md'
    achievements = gh_get_content(ach_path) or "No achievements this week"

    streak = data.get('current_streak', 0)
    journal_count = data.get('journal_count', 0)
    tasks_completed = data.get('total_tasks_completed', 0)
    achievements_count = data.get('achievements_count', 0)

    report = f"""
📅 *Weekly Report* - {now.strftime('%d %b %Y')}

🔥 Streak: {streak} days

📝 Journal: {journal_count} entries
✅ Tasks: {tasks_completed} completed
🏆 Achievements: {achievements_count} saved

*Week {week} Achievements:*
{achievements}
"""
    await update.message.reply_text(report, parse_mode='Markdown')

# ============================================
# MAIN
# ============================================

def main():
    if not TELEGRAM_BOT_TOKEN:
        print("❌ ERROR: TELEGRAM_BOT_TOKEN missing!")
        print("   Copy example.env to .env and fill in your details")
        return

    if not GITHUB_TOKEN:
        print("❌ ERROR: GITHUB_TOKEN missing!")
        print("   Copy example.env to .env and fill in your details")
        return

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status_cmd))
    app.add_handler(CommandHandler("note", note_cmd))
    app.add_handler(CommandHandler("idea", idea_cmd))
    app.add_handler(CommandHandler("link", link_cmd))
    app.add_handler(CommandHandler("journal", journal_cmd))
    app.add_handler(CommandHandler("reel", reel_cmd))
    app.add_handler(CommandHandler("start_task", start_task_cmd))
    app.add_handler(CommandHandler("end_task", end_task_cmd))
    app.add_handler(CommandHandler("tasks", tasks_cmd))
    app.add_handler(CommandHandler("achievement", achievement_cmd))
    app.add_handler(CommandHandler("report", report_cmd))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # Start scheduler
    start_scheduler(app.bot)

    print("🤖 OctaCat Buddy is running!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()