
import os
import tempfile
import asyncio
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بيكي ❤️\n"
        "ابعتي تسجيل المحاضرة كرسالة صوتية أو ملف صوتي، "
        "وهحوّله ليكي إلى نص."
    )

async def transcribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    await message.reply_text("استلمت التسجيل ❤️ جاري تفريغ المحاضرة...")

    audio = message.voice or message.audio or message.document

    if not audio:
        return

    if audio.file_size and audio.file_size > 20 * 1024 * 1024:
        await message.reply_text(
            "حجم التسجيل أكبر من 20 ميجابايت. "
            "ابعتيه في أجزاء أصغر."
        )
        return

    suffix = ".ogg" if message.voice else ".mp3"

    try:
        telegram_file = await audio.get_file()

        with tempfile.NamedTemporaryFile(
            suffix=suffix, delete=False
        ) as temp:
            path = temp.name

        await telegram_file.download_to_drive(custom_path=path)

        def make_transcription():
            with open(path, "rb") as audio_file:
                return client.audio.transcriptions.create(
                    model="gpt-4o-mini-transcribe",
                    file=audio_file
                )

        result = await asyncio.to_thread(make_transcription)
        text = result.text

        if not text:
            await message.reply_text("لم أتمكن من استخراج الكلام.")
            return

        for i in range(0, len(text), 4000):
            await message.reply_text(text[i:i + 4000])

    except Exception as e:
        print("Error:", e)
        await message.reply_text(
            "حصل خطأ أثناء التفريغ. حاولي مرة تانية."
        )

    finally:
        if "path" in locals() and os.path.exists(path):
            os.remove(path)

async def main():
    token = os.environ["TELEGRAM_BOT_TOKEN"]

    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(
        filters.VOICE | filters.AUDIO | filters.Document.AUDIO,
        transcribe
    ))

    print("Bot is running...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
