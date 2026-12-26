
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

    for index, card in enumerate(deck):
        piles[index % number].append(card)

    result = []

    for pile in piles:
        result.extend(pile)

    return result


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["waiting"] = True

    await update.message.reply_text(
        "👤 : تعداد حروف اسم؟"
    )


async def handle_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("waiting"):
        return

    text = update.message.text.strip()

    try:
        number = int(text)
    except ValueError:
        await update.message.reply_text(
            "لطفاً فقط عدد وارد کن."
        )
        return

    if number < 1:
        await update.message.reply_text(
            "عدد باید بزرگ‌تر از صفر باشد."
        )
        return

    if number > 10000:
        await update.message.reply_text(
            "عدد بیش از حد بزرگ است."
        )
        return

    context.user_data["waiting"] = False

    deck = create_deck()
    result = shuffle_into_piles(deck, number)

    output = "🃏 نتیجه نهایی:\n\n"

    for index, card in enumerate(result, start=1):
        output += f"{index}. {card}\n"

    await update.message.reply_text(output)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not set!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_number)
    )

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
