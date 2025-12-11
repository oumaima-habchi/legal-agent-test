# telegram_server.py

import os
from io import BytesIO

from dotenv import load_dotenv
from pypdf import PdfReader

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from legal_team import run_legal_analysis

# ----------------------------------------------------
# Load environment variables
# ----------------------------------------------------
load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN is missing in .env")


# ----------------------------------------------------
# Helper: extract text from first N pages of PDF
# ----------------------------------------------------
def extract_pdf_text(data: bytes, max_pages: int = 10) -> str:
    """
    Extract text from the first `max_pages` of a PDF.
    """
    reader = PdfReader(BytesIO(data))
    pages = reader.pages[:max_pages]
    text = ""
    for page in pages:
        page_text = page.extract_text() or ""
        text += page_text + "\n\n"
    return text.strip()


# ----------------------------------------------------
# Handlers
# ----------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /start command
    """
    msg = (
        "👋 Hello! I am your *Legal Contract Assistant*.\n\n"
        "➡️ Send me a *PDF contract* and I will:\n"
        "1. Read the contract\n"
        "2. Run the multi-agent legal analysis\n"
        "3. Send back a structured report.\n\n"
        "Please send a PDF file to begin."
    )
    await update.message.reply_text(msg)


async def handle_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming PDF documents.
    """
    document = update.message.document

    if document is None:
        await update.message.reply_text("Please send a PDF document.")
        return

    if document.mime_type != "application/pdf":
        await update.message.reply_text("I only analyse *PDF* files. Please send a PDF.")
        return

    await update.message.reply_text("📄 PDF received. Extracting text and running analysis, please wait...")

    # Download file bytes from Telegram
    file = await document.get_file()
    file_bytes = await file.download_as_bytearray()

    # Extract text
    contract_text = extract_pdf_text(file_bytes, max_pages=15)

    if not contract_text.strip():
        await update.message.reply_text(
            "I couldn't extract any text from this PDF. "
            "Please make sure it is not just a scanned image without OCR."
        )
        return

    # Run your existing multi-agent legal analysis
    try:
        result = run_legal_analysis(contract_text)
        report = result.get("raw", "").strip()
    except Exception as e:
        await update.message.reply_text(f"⚠️ Error while analysing the contract: {e}")
        return

    if not report:
        await update.message.reply_text("I couldn't generate a report. Please try with another PDF.")
        return

    # Telegram has a 4096-character limit per message → split if needed
    MAX_LEN = 4000
    chunks = [report[i : i + MAX_LEN] for i in range(0, len(report), MAX_LEN)]

    await update.message.reply_text("✅ Analysis complete. Sending the report...")

    for chunk in chunks:
        # send as plain text to avoid markdown escaping issues
        await update.message.reply_text(chunk)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle plain text messages.
    """
    await update.message.reply_text(
        "Hi! Please send me a *PDF contract* as a document. "
        "I'll analyse it and send you a structured legal report."
    )


# ----------------------------------------------------
# Main entry point
# ----------------------------------------------------
def main() -> None:
    """
    Start the Telegram bot using long polling.
    No ngrok or webhook needed.
    """
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # /start command
    application.add_handler(CommandHandler("start", start))

    # PDF documents
    application.add_handler(MessageHandler(filters.Document.PDF, handle_pdf))

    # Any other text
    application.add_handler(
        MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text)
    )

    print("🤖 Telegram bot is running. Press CTRL+C to stop.")
    application.run_polling()


if __name__ == "__main__":
    main()
