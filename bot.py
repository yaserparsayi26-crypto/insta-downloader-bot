import os
import re
import shutil
import uuid
import instaloader
import asyncio
from concurrent.futures import ThreadPoolExecutor
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# 🔑 توکن ربات تلگرام
TOKEN = "8107890088:AAH2NM6mRGPeAN3M2KN-_g0fdvRaLAR28Yg"

# 📁 مسیر اصلی دانلودها
BASE_DOWNLOAD_DIR = "downloads"
os.makedirs(BASE_DOWNLOAD_DIR, exist_ok=True)

# ⚙️ ساخت ThreadPool برای همزمانی تا 10 دانلود
executor = ThreadPoolExecutor(max_workers=10)

# 🎬 تابع دانلود فقط ویدیو از پست یا ریل عمومی
def download_instagram_video(url, user_id):
    session_dir = os.path.join(BASE_DOWNLOAD_DIR, f"{user_id}_{uuid.uuid4().hex[:8]}")
    os.makedirs(session_dir, exist_ok=True)

    try:
        # استخراج shortcode از لینک
        match = re.search(r"(?:/p/|/reel/|/tv/)([A-Za-z0-9_-]+)/", url)
        if not match:
            shutil.rmtree(session_dir, ignore_errors=True)
            return None

        shortcode = match.group(1)

        loader = instaloader.Instaloader(
            dirname_pattern=session_dir,
            download_videos=True,
            save_metadata=False,
            download_comments=False,
            download_video_thumbnails=False
        )

        post = instaloader.Post.from_shortcode(loader.context, shortcode)

        if post.is_video:
            loader.download_post(post, target=session_dir)
            for root, dirs, files in os.walk(session_dir):
                for file in files:
                    if file.endswith(".mp4"):
                        return os.path.join(root, file)
            return None
        else:
            return "no_video"

    except Exception as e:
        print("⚠️ خطا در دانلود:", e)
        return None


# 🧠 دستور /dl
async def download_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("📎 لینک یادت رفت! بنویس:\n/dl https://www.instagram.com/reel/xxxxx/")
        return

    url = context.args[0]
    user_id = update.message.from_user.id
    await update.message.reply_text("🎬 دارم ویدیوت رو می‌گیرم، صبر کن ⏳")

    loop = asyncio.get_event_loop()
    # اجرای دانلود در ThreadPool
    file_path = await loop.run_in_executor(executor, download_instagram_video, url, user_id)

    if file_path == "no_video":
        await update.message.reply_text("😅 این پست فقط عکس بود، ویدیو نداشت!")
    elif file_path and file_path.endswith(".mp4"):
        await update.message.reply_video(video=open(file_path, "rb"))
        await update.message.reply_text("✅ بفرما رفیق! ویدیوت آماده‌ست 🎥")
    else:
        await update.message.reply_text("❌ نتونستم ویدیو رو دانلود کنم. احتمالاً لینک اشتباهه یا پست خصوصیه.")

    # پاک‌کردن پوشه موقت
    if file_path:
        user_dir = os.path.dirname(file_path)
        if os.path.exists(user_dir):
            shutil.rmtree(user_dir, ignore_errors=True)


# 👋 دستور /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 سلام!\n"
        "من ربات دانلود ویدیوی اینستاگرامم 🎥\n"
        "فقط بنویس:\n"
        "/dl لینک_پست"
    )


# 🚀 اجرای ربات
if __name__ == "__main__":
    print("🤖 ربات در حال اجراست...")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("dl", download_command))
    app.run_polling()