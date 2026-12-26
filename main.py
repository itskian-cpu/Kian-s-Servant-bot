
import os
import random
import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = [
    "A", "2", "3", "4", "5", "6", "7",
    "8", "9", "10", "J", "Q", "K"
]


def create_deck():
    deck = [
        f"{rank}{suit}"
        for suit in SUITS
        for rank in RANKS
    ]
    random.SystemRandom().shuffle(deck)
    return deck


def shuffle_into_piles(deck, number):
    piles = [[] for _ in range(number)]

    for card_index, card in enumerate(deck):
        pile_index = card_index % number
        piles[pile_index].append(card)

    return piles


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["waiting"] = True
    await update.message.reply_text(
        "🃏 تعداد دسته‌ها را وارد کن:"
    )


async def handle_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("waiting"):
        return

    text = update.message.text.strip()

    try:
        number = int(text)
    except ValueError:
        await update.message.reply_text("لطفاً فقط عدد وارد کن.")
        return

    if number < 1 or number > 52:
        await update.message.reply_text(
            "تعداد دسته‌ها باید بین ۱ تا ۵۲ باشد."
        )
        return

    context.user_data["waiting"] = False

    deck = create_deck()
    piles = shuffle_into_piles(deck, number)

    output = "🃏 دسته‌های نهایی:\n\n"

    for index, pile in enumerate(piles, start=1):
        output += f"دسته {index}: {' | '.join(pile)}\n"

    await update.message.reply_text(output)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not set!")

    if not EXTERNAL_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL is not set!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_number)
    )

    print("Bot is starting with webhook...")

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path=TOKEN,
        webhook_url=f"{EXTERNAL_URL.rstrip('/')}/{TOKEN}"
    )


if __name__ == "__main__":
    main()
