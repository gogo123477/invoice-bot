"""
בוט טלגרם לקליטת חשבוניות/קבלות (תמונה או PDF), חילוץ נתונים באמצעות Claude,
ושמירה בגיליון Google Sheets מרוכז - מוכן להעברה לרואה החשבון.
"""
import logging
import os

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from claude_extract import extract_invoice_data
from sheets import append_invoice, ensure_headers

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

MAX_FILE_SIZE_MB = 20


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "היי! שלח לי תמונה או קובץ PDF של חשבונית/קבלה, "
        "ואני אזהה ממנה את הספק, הסכום והתאריך, ואשמור הכל בגיליון המרוכז "
        "כדי שיהיה מוכן לרואה החשבון.\n\n"
        "פקודות:\n/start - הודעה זו"
    )


async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    processing_msg = await msg.reply_text("מקבל, מעבד את החשבונית...")

    try:
        if msg.photo:
            tg_file = await msg.photo[-1].get_file()
            media_type = "image/jpeg"
        elif msg.document:
            mime = msg.document.mime_type or ""
            if "pdf" in mime:
                media_type = "application/pdf"
            elif mime.startswith("image/"):
                media_type = mime
            else:
                await processing_msg.edit_text(
                    "אני תומך רק בתמונות (jpg/png) או קבצי PDF."
                )
                return
            if msg.document.file_size and msg.document.file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
                await processing_msg.edit_text(f"הקובץ גדול מדי (מעל {MAX_FILE_SIZE_MB}MB).")
                return
            tg_file = await msg.document.get_file()
        else:
            return

        file_bytes = await tg_file.download_as_bytearray()

        data = extract_invoice_data(bytes(file_bytes), media_type)

        username = msg.from_user.username or msg.from_user.first_name or "unknown"
        append_invoice(data, username)

        summary = (
            "נשמר בהצלחה בגיליון ✅\n\n"
            f"ספק: {data.get('vendor_name') or 'לא זוהה'}\n"
            f"סכום: {data.get('amount') or '?'} {data.get('currency') or ''}\n"
            f"תאריך: {data.get('invoice_date') or 'לא זוהה'}\n"
            f"מספר חשבונית: {data.get('invoice_number') or '-'}\n"
            f"קטגוריה: {data.get('category') or '-'}\n\n"
            "אם משהו לא נכון - אפשר לתקן ידנית בגיליון."
        )
        await processing_msg.edit_text(summary)

    except Exception:
        logger.exception("Failed to process invoice")
        await processing_msg.edit_text(
            "משהו נכשל בעיבוד החשבונית. נסה לשלוח תמונה ברורה יותר, "
            "או ודא שהקובץ הוא חשבונית/קבלה תקינה."
        )


def main():
    token = os.environ["TELEGRAM_BOT_TOKEN"]

    ensure_headers()

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL, handle_file))

    logger.info("Bot starting (polling)...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
