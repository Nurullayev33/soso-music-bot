import os
import time
import telebot
import yt_dlp

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

bot = telebot.TeleBot(BOT_TOKEN)


def is_supported_url(text: str) -> bool:
    if not text:
        return False
    url = text.strip().lower()
    return ("http://" in url or "https://" in url) and (
        "instagram.com" in url or "tiktok.com" in url
    )


def download_audio(url: str, output_prefix: str) -> tuple[str, str]:
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": f"{output_prefix}.%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get("title") or info.get("track") or "Audio"
        artist = info.get("artist") or info.get("uploader") or ""
        display_name = f"{artist} - {title}".strip(" -")
        return f"{output_prefix}.mp3", display_name


@bot.message_handler(commands=["start"])
def send_welcome(message):
    bot.reply_to(
        message,
        "Salom! 👋\n\n"
        "Menga **Instagram Reels** yoki **TikTok** havolasini yuboring — "
        "men undan **MP3** musiqa ajratib beraman.",
        parse_mode="Markdown",
    )


@bot.message_handler(func=lambda m: True)
def handle_message(message):
    text = (message.text or "").strip()

    if not is_supported_url(text):
        bot.reply_to(
            message,
            "Iltimos, faqat **Instagram Reels** yoki **TikTok** havolasini yuboring.",
            parse_mode="Markdown",
        )
        return

    status_msg = bot.reply_to(message, "⏳ Audio ajratilmoqda...")
    prefix = f"audio_{message.chat.id}_{int(time.time())}"
    mp3_path = None

    try:
        mp3_path, display_name = download_audio(text, prefix)

        with open(mp3_path, "rb") as audio_file:
            bot.send_audio(
                message.chat.id,
                audio_file,
                title=display_name[:64],
                caption="✅ Tayyor! Yana link yuboring.",
            )

        bot.delete_message(message.chat.id, status_msg.message_id)

    except Exception as e:
        bot.edit_message_text(
            "❌ Audio ajratib bo‘lmadi. Havola ochiq (public) ekanligini tekshirib, qayta yuboring.",
            message.chat.id,
            status_msg.message_id,
        )
        print(f"Xato: {e}")

    finally:
        if mp3_path and os.path.exists(mp3_path):
            try:
                os.remove(mp3_path)
            except OSError:
                pass


print("Bot ishga tushdi...")
bot.infinity_polling(skip_pending=True)
