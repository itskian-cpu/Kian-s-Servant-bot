import os
import random
import logging

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
ADMIN_ID = 8058769978

rng = random.SystemRandom()

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = [
    "A", "2", "3", "4", "5", "6", "7",
    "8", "9", "10", "J", "Q", "K"
]

# منوی اصلی
MENU = ReplyKeyboardMarkup(
    [
        ["👤 پاسور معمولی", "👤 Yes or No"],
        ["👤 تاروت"]
    ],
    resize_keyboard=True
)

# منوی انتخاب تعداد کارت تاروت
TAROT_SPREAD_MENU = ReplyKeyboardMarkup(
    [
        ["۳ کارت", "۵ کارت"],
        ["لغو"]
    ],
    resize_keyboard=True
)

MEANINGS = {
    "A": "علاقه و دوست داشتن",
    "2": "شک و تردید",
    "3": "قصد جدی برای رابطه",
    "4": "گره و مشکل",
    "5": "ناراحتی و دلخوری",
    "6": "ارتباط تلفنی، پیام یا تماس",
    "7": "فکر کردن به تو",
    "8": "جذابیت ظاهری",
    "9": "پسندیدن رفتار و شخصیت",
    "10": "فاصله و دوری",
    "Q": "حضور یک رقیب یا حس مالکیت",
    "J": "حضور یک رقیب یا حس مالکیت",
    "K": "آگاهی از میزان علاقه تو"
}

INTENT_TYPES = {
    "کات": ["کات", "قطع", "جدا", "اکس", "سابق"],
    "کراش": ["کراش", "علاقه", "دوست", "پسند"],
    "رابطه": ["رابطه", "پارتنر", "نامزد", "همسر"]
}


def create_deck():
    deck = [
        f"{rank}{suit}"
        for suit in SUITS
        for rank in RANKS
    ]
    rng.shuffle(deck)
    return deck


def shuffle_into_piles(deck, number):
    piles = [[] for _ in range(number)]

    for i, card in enumerate(deck):
        piles[i % number].append(card)

    return piles


def find_selected_cards(cards):
    ranks = [card[:-1] for card in cards]
    counts = {}

    for i in range(len(ranks)):
        if i + 1 < len(ranks) and ranks[i] == ranks[i + 1]:
            rank = ranks[i]
            counts[rank] = counts.get(rank, 0) + 1

        elif i + 2 < len(ranks) and ranks[i] == ranks[i + 2]:
            rank = ranks[i]
            counts[rank] = counts.get(rank, 0) + 1

    return counts


def interpret_card(rank, intent, gender):
    if rank == "A":
        if any(x in intent for x in INTENT_TYPES["کات"]):
            return "هنوز نشونه‌ای از علاقه و احساس باقی مونده."
        if any(x in intent for x in INTENT_TYPES["کراش"]):
            return "بهت علاقه داره و احتمالاً نسبت بهت بی‌تفاوت نیست."
        return "این کارت از علاقه و احساس عاطفی خبر می‌ده."

    if rank == "2":
        return "هنوز مطمئن نیست و بین دو حالت مردده."

    if rank == "3":
        return "انگار موضوع رابطه براش جدی‌تر از یه سرگرمی ساده‌ست."

    if rank == "4":
        return "یه مانع یا مسئله حل‌نشده بینتونه."

    if rank == "5":
        return "دلخوری یا ناراحتی روی این ارتباط سایه انداخته."

    if rank == "6":
        return "احتمال پیام، تماس یا دوباره باز شدن راه ارتباط دیده می‌شه."

    if rank == "7":
        return "به نظر میاد هنوز بهت فکر می‌کنه."

    if rank == "8":
        return "جذابیت ظاهریت براش قابل توجهه."

    if rank == "9":
        return "رفتار و شخصیتت براش جذابه."

    if rank == "10":
        return "بین شما فاصله یا سردی دیده می‌شه."

    if rank == "K":
        return "می‌دونه چقدر بهش علاقه داری."

    if rank == "Q":
        if gender == "پسر":
            return "ممکنه پای رقیب یا شخص دیگه‌ای وسط باشه."
        return "می‌تونه نشونه حس مالکیت و حساسیت عاطفی باشه."

    if rank == "J":
        if gender == "دختر":
            return "ممکنه پای رقیب یا شخص دیگه‌ای وسط باشه."
        return "می‌تونه نشونه حس مالکیت و حساسیت عاطفی باشه."

    return MEANINGS.get(rank, "")


async def notify_admin(update, context):
    """ارسال فقط نام، یوزرنیم و آیدی عددی کاربر برای مدیر."""
    user = update.effective_user

    if not user or user.id == ADMIN_ID:
        return

    username = f"@{user.username}" if user.username else "ندارد"
    first_name = user.first_name or "ندارد"

    message = (
        "🆕 کاربر جدید ربات\n\n"
        f"👤 نام: {first_name}\n"
        f"📛 یوزرنیم: {username}\n"
        f"🆔 آیدی عددی: {user.id}"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=message
        )
    except Exception:
        logging.exception("Could not send new-user notification to admin")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await notify_admin(update, context)

    await update.message.reply_text(
        "سلام! خوش اومدی 💙\n\n"
        "از منوی زیر بخش موردنظرت رو انتخاب کن:",
        reply_markup=MENU
    )


async def cancel(update, context):
    context.user_data.clear()

    await update.message.reply_text(
        "عملیات لغو شد.",
        reply_markup=MENU
    )


# ---------------- PASSOR ----------------

async def ordinary_start(update, context):
    context.user_data.clear()
    context.user_data["state"] = "number"

    await update.message.reply_text(
        "🪽 تعداد حروف اسمی شخص رو وارد کن:"
    )


async def ordinary_result(update, context, number):
    deck = create_deck()
    piles = shuffle_into_piles(deck, number)

    output = "💙 دسته‌های نهایی:\n\n"

    for i, pile in enumerate(piles, 1):
        output += f"دسته {i}: {' | '.join(pile)}\n"

    all_cards = [
        card
        for pile in piles
        for card in pile
    ]

    all_ranks = [
        card[:-1]
        for card in all_cards
    ]

    output += "\nترتیب کامل کارت‌ها:\n"
    output += "-".join(all_ranks)

    selected = find_selected_cards(all_cards)

    output += "\n\nکارت‌های تکراری:\n"

    if selected:
        output += " | ".join(
            f"{rank} (تعداد تکرار: {count})"
            for rank, count in selected.items()
        )
    else:
        output += "هیچ جفت یا الگوی مشابهی پیدا نشد."

    context.user_data["selected_cards"] = selected
    context.user_data["state"] = "intent"

    await update.message.reply_text(output)

    await update.message.reply_text(
        "حالا نیتت رو بگو 🫂\n"
        "مثلاً: کراش، رابطه فعلی، رابطه کات‌شده، "
        "احساسات طرف مقابل یا هر چیزی که توی ذهنت هست."
    )


async def ask_gender(update, context):
    context.user_data["state"] = "gender"

    await update.message.reply_text(
        "فال درباره احساسات دختره یا پسر؟\n"
        "فقط بنویس: دختر یا پسر"
    )


async def ordinary_interpret(update, context, gender):
    selected = context.user_data.get("selected_cards", {})
    intent = context.user_data.get("intent", "")

    if not selected:
        result = "هیچ کارت تکراری برای تفسیر پیدا نشد."
    else:
        result = "✨ تفسیر نهایی کارت‌ها:\n\n"

        for rank, count in selected.items():
            result += f"{rank}: "
            result += interpret_card(rank, intent, gender)

            if count > 1:
                result += (
                    f"\nاین نشونه {count} بار تکرار شده؛ "
                    "پس تأکیدش در این فال پررنگ‌تره."
                )

            result += "\n\n"

    await update.message.reply_text(
        result,
        reply_markup=MENU
    )

    context.user_data.clear()


# ---------------- YES OR NO ----------------

async def yes_no(update, context):
    context.user_data.clear()

    deck = create_deck()

    for _ in range(3):
        rng.shuffle(deck)

    sections = [
        deck[i * 9:(i + 1) * 9]
        for i in range(6)
    ]

    selected = [
        rng.choice(section)
        for section in sections
    ]

    red = sum(
        card[-1] in ["♥", "♦"]
        for card in selected
    )

    black = 6 - red

    result = "👤 فال Yes or No\n\n"
    result += "کارت‌های انتخاب‌شده:\n"
    result += " | ".join(selected)
    result += "\n\n"

    if red > black:
        result += "💙 جواب: آره"
    elif black > red:
        result += "💙 جواب: نه"
    else:
        result += "✨ جواب: احتمال ۵۰-۵۰"

    await update.message.reply_text(
        result,
        reply_markup=MENU
    )


# ---------------- TAROT ----------------

MAJOR = {
    "احمق": "شروع تازه، تجربه جدید و قدم گذاشتن در مسیری ناشناخته.",
    "جادوگر": "توانایی، اراده و فرصت ساختن چیزی که می‌خواهی.",
    "کاهنه اعظم": "راز، شهود و احساساتی که هنوز آشکار نشده‌اند.",
    "امپراتریس": "عشق، رشد، توجه و شکوفایی عاطفی.",
    "امپراتور": "ثبات، کنترل، مسئولیت و چارچوب.",
    "کاهن اعظم": "تعهد، سنت و رابطه‌ای با چارچوب مشخص.",
    "عاشقان": "انتخاب قلبی، کشش و پیوند عاطفی.",
    "ارابه": "حرکت، اراده و پیشرفت بعد از تردید.",
    "قدرت": "صبوری، کنترل احساسات و قدرت درونی.",
    "گوشه‌نشین": "تنهایی، فکر کردن و نیاز به فاصله.",
    "چرخ سرنوشت": "تغییر شرایط و اتفاقی غیرمنتظره.",
    "عدالت": "حقیقت، تصمیم منطقی و نتیجه رفتارها.",
    "مرد آویخته": "توقف، انتظار و نگاه از زاویه‌ای تازه.",
    "مرگ": "پایان یک مرحله و شروع تحولی تازه.",
    "اعتدال": "تعادل، صبر و هماهنگی.",
    "شیطان": "وابستگی، وسوسه و رابطه پیچیده.",
    "برج": "تغییر ناگهانی و فرو ریختن یک وضعیت ناپایدار.",
    "ستاره": "امید، آرامش و ترمیم احساسات.",
    "ماه": "ابهام، ترس، خیال و چیزهای پنهان.",
    "خورشید": "وضوح، شادی و اتفاقات مثبت.",
    "داوری": "بازنگری گذشته و تصمیمی مهم.",
    "جهان": "تکمیل یک چرخه و رسیدن به مرحله‌ای تازه."
}

SUIT_MEANINGS = {
    "جام": "احساسات، عشق و ارتباط عاطفی",
    "شمشیر": "فکر، تصمیم، گفتگو و چالش ذهنی",
    "چوبدست": "اشتیاق، حرکت، انگیزه و شروع",
    "سکه": "ثبات، امنیت و مسائل واقعی زندگی"
}

RANK_MEANINGS = {
    "آس": "شروع و فرصت تازه",
    "دو": "تعادل و انتخاب دوطرفه",
    "سه": "رشد و شکل‌گیری ارتباط",
    "چهار": "ثبات یا توقف",
    "پنج": "تنش و چالش",
    "شش": "حرکت رو به جلو و تغییر",
    "هفت": "صبر و ارزیابی",
    "هشت": "تلاش و پیشرفت",
    "نه": "نتیجه نزدیک و پختگی",
    "ده": "پایان یک چرخه",
    "سرباز": "پیام، کنجکاوی و شروع یادگیری",
    "شوالیه": "حرکت، پیگیری و اقدام",
    "ملکه": "درک، بلوغ و توجه",
    "شاه": "کنترل، تسلط و مسئولیت"
}

TAROT_RANKS = list(RANK_MEANINGS.keys())
TAROT_SUITS = list(SUIT_MEANINGS.keys())

POSITIONS_3 = [
    "گذشته",
    "حال",
    "آینده"
]

POSITIONS_5 = [
    "وضعیت فعلی",
    "گذشته و ریشه موضوع",
    "مانع اصلی",
    "مسیر پیش رو",
    "نتیجه احتمالی"
]


def create_tarot_deck():
    deck = []

    for name, meaning in MAJOR.items():
        deck.append((name, meaning))

    for suit in TAROT_SUITS:
        for rank in TAROT_RANKS:
            name = f"{rank} {suit}"

            meaning = (
                f"{SUIT_MEANINGS[suit]}؛ "
                f"{RANK_MEANINGS[rank]}."
            )

            deck.append((name, meaning))

    return deck


async def tarot_start(update, context):
    context.user_data.clear()
    context.user_data["state"] = "tarot_spread"

    await update.message.reply_text(
        "🪽 نوع چیدمان تاروت رو انتخاب کن:\n\n"
        "۳ کارت: گذشته، حال، آینده\n"
        "۵ کارت: وضعیت، ریشه، مانع، مسیر و نتیجه\n\n"
        "یکی از دکمه‌های زیر رو انتخاب کن:",
        reply_markup=TAROT_SPREAD_MENU
    )


# ---------------- TAROT SUMMARY ----------------

def make_tarot_summary(cards, count, intent):
    def describe(card):
        meaning = card["meaning"]

        if card["reversed"]:
            return (
                f"انرژی {card['name']} در حالت معکوسه؛ "
                f"یعنی {meaning} ممکنه فعلاً با تردید، "
                "تأخیر یا پیچیدگی همراه شده باشه."
            )

        return f"کارت {card['name']} نشون‌دهنده‌ی {meaning} است."

    lines = []

    if count == 3:
        past, present, future = cards

        lines.append(
            f"ببین، ریشه‌ی این موضوع به کارت {past['name']} "
            f"برمی‌گرده. {describe(past)} "
            "این کارت نشون می‌ده چه چیزی از گذشته روی شرایط "
            "الان تأثیر گذاشته."
        )

        lines.append(
            f"اما چیزی که الان بیشتر اهمیت داره، "
            f"کارت {present['name']} هست. {describe(present)} "
            "یعنی وضعیت فعلی موضوع تحت تأثیر همین انرژی قرار داره."
        )

        lines.append(
            f"برای ادامه‌ی مسیر، کارت {future['name']} اومده. "
            f"{describe(future)} "
            "این کارت جهت احتمالی اتفاقات رو نشون می‌ده؛ "
            "البته نه یک آینده‌ی تغییرناپذیر."
        )

        lines.append(
            "وقتی این سه کارت رو کنار هم می‌ذاریم، "
            "می‌بینیم گذشته چطور به وضعیت امروز رسیده "
            "و این وضعیت چه مسیری ممکنه در ادامه پیدا کنه."
        )

    else:
        current, root, obstacle, path, outcome = cards

        lines.append(
            f"اول از همه کارت {current['name']} وضعیت فعلی رو نشون می‌ده. "
            f"{describe(current)}"
        )

        lines.append(
            f"در ریشه‌ی ماجرا کارت {root['name']} قرار گرفته. "
            f"{describe(root)} "
            "این کارت به چیزی اشاره می‌کنه که شاید از اول "
            "روی این موضوع تأثیر گذاشته باشه."
        )

        lines.append(
            f"اما مانع اصلی کارت {obstacle['name']} هست. "
            f"{describe(obstacle)} "
            "این همون بخشی از ماجراست که ممکنه جلوی پیشرفت "
            "یا روشن شدن شرایط رو بگیره."
        )

        lines.append(
            f"برای مسیر پیش رو کارت {path['name']} ظاهر شده. "
            f"{describe(path)} "
            "این کارت به مسیری اشاره می‌کنه که می‌تونه "
            "به روشن‌تر شدن وضعیت کمک کنه."
        )

        lines.append(
            f"و در نهایت کارت {outcome['name']} در جایگاه نتیجه قرار گرفته. "
            f"{describe(outcome)} "
            "این کارت محتمل‌ترین جهت نمادین این چیدمان رو نشون می‌ده."
        )

    reversed_count = sum(card["reversed"] for card in cards)

    if reversed_count == 0:
        lines.append(
            "نکته‌ی مهم اینه که هیچ‌کدوم از کارت‌ها معکوس نیستن؛ "
            "پس در این چیدمان انرژی کارت‌ها بیشتر به شکل مستقیم "
            "و آشکار تفسیر می‌شه."
        )

    elif reversed_count >= count // 2 + 1:
        lines.append(
            "چیزی که در کل چیدمان جلب توجه می‌کنه، "
            "تعداد زیاد کارت‌های معکوسه. این ترکیب بیشتر از "
            "تردید، تأخیر یا مسائلی حرف می‌زنه که هنوز حل نشده‌ان."
        )

    return "\n\n".join(lines)


# ---------------- TAROT READING ----------------

async def tarot_reading(update, context):
    count = context.user_data["tarot_count"]
    intent = context.user_data["tarot_intent"]

    deck = create_tarot_deck()
    rng.shuffle(deck)

    selected = rng.sample(deck, count)

    positions = (
        POSITIONS_3
        if count == 3
        else POSITIONS_5
    )

    cards = []

    output = "🪽 فال تاروت تو\n\n"
    output += f"نیت: {intent}\n\n"

    for i, (name, meaning) in enumerate(selected):
        reversed_card = rng.choice([True, False])

        card = {
            "name": name,
            "meaning": meaning,
            "reversed": reversed_card
        }

        cards.append(card)

        output += f"{i + 1}. {positions[i]}\n"
        output += f"کارت: {name}\n"

        if reversed_card:
            output += "حالت: معکوس\n"
            output += (
                "تعبیر: این کارت در حالت معکوس قرار گرفته.\n"
            )
        else:
            output += "حالت: مستقیم\n"

        output += f"مفهوم کارت: {meaning}\n\n"

    summary = make_tarot_summary(cards, count, intent)

    output += "━━━━━━━━━━━━━━\n"
    output += "💙 جمع‌بندی و تفسیر نهایی\n\n"
    output += summary

    await update.message.reply_text(
        output,
        reply_markup=MENU
    )

    context.user_data.clear()


# ---------------- MESSAGE HANDLER ----------------

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    state = context.user_data.get("state")

    # انتخاب پنل‌ها
    if text == "👤 پاسور معمولی":
        await ordinary_start(update, context)
        return

    if text == "👤 Yes or No":
        await yes_no(update, context)
        return

    if text == "👤 تاروت":
        await tarot_start(update, context)
        return

    if text == "لغو":
        await cancel(update, context)
        return

    # دریافت تعداد دسته‌های پاسور
    if state == "number":
        try:
            number = int(text)
        except ValueError:
            await update.message.reply_text("فقط عدد وارد کن.")
            return

        if not 1 <= number <= 52:
            await update.message.reply_text(
                "عدد باید بین ۱ تا ۵۲ باشه."
            )
            return

        await ordinary_result(update, context, number)
        return

    # دریافت نیت پاسور
    if state == "intent":
        context.user_data["intent"] = text
        await ask_gender(update, context)
        return

    # دریافت جنسیت برای تفسیر پاسور
    if state == "gender":
        if "پسر" in text:
            gender = "پسر"
        elif "دختر" in text:
            gender = "دختر"
        else:
            await update.message.reply_text(
                "فقط بنویس دختر یا پسر."
            )
            return

        await ordinary_interpret(update, context, gender)
        return

    # دریافت تعداد کارت تاروت
    if state == "tarot_spread":
        if text in ["۳ کارت", "3", "۳"]:
            count = 3
        elif text in ["۵ کارت", "5", "۵"]:
            count = 5
        else:
            await update.message.reply_text(
                "یکی از دکمه‌های ۳ کارت یا ۵ کارت رو انتخاب کن.",
                reply_markup=TAROT_SPREAD_MENU
            )
            return

        context.user_data["tarot_count"] = count
        context.user_data["state"] = "tarot_intent"

        await update.message.reply_text(
            "حالا نیتت رو بگو \n\n"
            "مثلاً:\n"
            "احساسی\n"
            "آینده\n"
            "رابطه کات‌شده\n"
            "کراش\n"
            "رابطه فعلی\n"
            "یا هر نیت دیگه‌ای که داری."
        )
        return

    # دریافت نیت تاروت
    if state == "tarot_intent":
        context.user_data["tarot_intent"] = text
        await tarot_reading(update, context)
        return

    await update.message.reply_text(
        "از منوی پایین یکی از پنل‌ها رو انتخاب کن.",
        reply_markup=MENU
    )


# ---------------- MAIN ----------------

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not set!")

    if not EXTERNAL_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL is not set!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("cancel", cancel)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    print("Bot is running...")

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path=TOKEN,
        webhook_url=f"{EXTERNAL_URL.rstrip('/')}/{TOKEN}"
    )


if __name__ == "__main__":
    main()
