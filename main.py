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

# ---------------- SETTINGS ----------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

TOKEN = os.getenv("BOT_TOKEN")
EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
ADMIN_ID = 8058769978

rng = random.SystemRandom()

SUITS = ["♠", "♥", "♦", "♣"]

RANKS = [
    "A", "2", "3", "4", "5", "6", "7",
    "8", "9", "10", "J", "Q", "K"
]

MENU = ReplyKeyboardMarkup(
    [
        ["👤 پاسور معمولی", "👤 Yes or No"],
        ["👤 تاروت"]
    ],
    resize_keyboard=True
)

TAROT_SPREAD_MENU = ReplyKeyboardMarkup(
    [
        ["۳ کارت", "۵ کارت"],
        ["لغو"]
    ],
    resize_keyboard=True
)


# ---------------- COMMON HELPERS ----------------

async def send_long_message(update, text, reply_markup=None, limit=3800):
    if len(text) <= limit:
        await update.message.reply_text(
            text,
            reply_markup=reply_markup
        )
        return

    chunks = []
    current = ""

    for paragraph in text.split("\n\n"):
        if len(paragraph) > limit:
            if current:
                chunks.append(current)
                current = ""

            while len(paragraph) > limit:
                cut = paragraph.rfind("\n", 0, limit)

                if cut < limit // 2:
                    cut = limit

                chunks.append(paragraph[:cut])
                paragraph = paragraph[cut:].strip()

            if paragraph:
                current = paragraph

            continue

        candidate = (
            current + "\n\n" + paragraph
            if current else paragraph
        )

        if len(candidate) > limit:
            if current:
                chunks.append(current)
            current = paragraph
        else:
            current = candidate

    if current:
        chunks.append(current)

    for i, chunk in enumerate(chunks):
        markup = reply_markup if i == len(chunks) - 1 else None

        await update.message.reply_text(
            chunk,
            reply_markup=markup
        )


# ============================================================
# PASSOR
# ============================================================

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
            return "💙هنوز یه ردی از علاقه و احساس باقی مونده؛ این ارتباط کاملاً بی‌اثر نبوده."

        if any(x in intent for x in INTENT_TYPES["کراش"]):
            return "این شخص نسبت بهت بی‌تفاوت نیست و احتمالاً یه کشش یا علاقه‌ای وجود داره."

        return "اینجا پای علاقه و احساس وسطه؛ یه چیزی فراتر از بی‌تفاوتی دیده می‌شه."

    if rank == "2":
        return "طرف هنوز دودله؛ انگار خودش هم دقیق نمی‌دونه چی می‌خواد."

    if rank == "3":
        return "این کارت از قصد جدی‌تر حرف می‌زنه؛ موضوع لزوماً یه سرگرمی گذرا نیست."

    if rank == "4":
        return "یه گره بینتونه که تا باز نشه، اوضاع درست جلو نمی‌ره."

    if rank == "5":
        return "دلخوری و ناراحتی وجود داره. یه چیزی هنوز ته دل یکی‌تون مونده."

    if rank == "6":
        return "احتمال پیام، تماس یا باز شدن دوباره راه ارتباط وجود داره."

    if rank == "7":
        return "این کارت می‌گه هنوز فکرت از ذهنش کامل بیرون نرفته."

    if rank == "8":
        return "جذابیت ظاهریت براش پررنگه و احتمالاً توجهش رو جلب کردی."

    if rank == "9":
        return "از رفتار و شخصیتت خوشش میاد؛ فقط ظاهر مطرح نیست."

    if rank == "10":
        return "بینتون فاصله افتاده و فعلاً سردی این ارتباط بیشتر از نزدیکی به چشم میاد."

    if rank == "K":
        return "از علاقه تو خبر داره و احتمالاً متوجه شده چه حسی بهش داری."

    if rank == "Q":
        if gender == "پسر":
            return "احتمال حضور یه شخص دیگه یا حساسیت عاطفی در این ماجرا مطرحه."

        return "این کارت از حس مالکیت، حساسیت یا درگیری عاطفی حرف می‌زنه."

    if rank == "J":
        if gender == "دختر":
            return "احتمال حضور یه شخص دیگه یا دخالت فردی در این ماجرا مطرحه."

        return "این کارت از حس مالکیت، حساسیت یا درگیری عاطفی حرف می‌زنه."

    return MEANINGS.get(rank, "")


async def notify_admin(update, context):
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
        logger.exception("Could not notify admin")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await notify_admin(update, context)

    await update.message.reply_text(
        "سلام! خوش اومدی 💙\n\n"
        "از پنل زیر بخش مورد نظرت رو انتخاب کن:",
        reply_markup=MENU
    )


async def cancel(update, context):
    context.user_data.clear()

    await update.message.reply_text(
        "عملیات لغو شد.",
        reply_markup=MENU
    )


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

    await send_long_message(update, output)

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
                    "پس تأکیدش توی این فال بیشتره."
                )

            result += "\n\n"

    await send_long_message(
        update,
        result,
        reply_markup=MENU
    )

    context.user_data.clear()


# ============================================================
# YES OR NO
# ============================================================

async def yes_no(update, context):
    context.user_data.clear()

    deck = create_deck()
    selected = rng.sample(deck, 6)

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
        result += "💙🪽 جواب: آره"
    elif black > red:
        result += "💙🪽 جواب: نه"
    else:
        result += "✨ جواب: احتمال ۵۰-۵۰"

    await update.message.reply_text(
        result,
        reply_markup=MENU
    )


# ============================================================
# TAROT ENGINE
# ============================================================

MAJOR_CARDS = {
    "احمق": (
        "شروع تازه، هیجان و وارد شدن به یه مسیر ناشناخته.",
        "بی‌فکری، تصمیم عجولانه یا ترس از شروع."
    ),
    "جادوگر": (
        "قدرت عمل، جذابیت، اراده و توانایی به نتیجه رسوندن خواسته.",
        "حرف زیاد و عمل کم؛ یا استفاده نکردن از فرصت."
    ),
    "کاهنه اعظم": (
        "احساسات پنهان، سکوت و چیزهایی که هنوز گفته نشده.",
        "ابهام، پنهان‌کاری و فرار از روبه‌رو شدن با حقیقت."
    ),
    "امپراتریس": (
        "علاقه، محبت، جذابیت و رشد یک ارتباط.",
        "کمبود توجه، وابستگی یا یک‌طرفه شدن محبت."
    ),
    "امپراتور": (
        "ثبات، جدیت، مسئولیت و تصمیم محکم.",
        "لجبازی، کنترل‌گری و نخواستنِ کوتاه اومدن."
    ),
    "کاهن اعظم": (
        "تعهد، رابطه جدی، رسمیت و پایبندی.",
        "ترس از تعهد یا نخواستنِ محدود شدن."
    ),
    "عاشقان": (
        "عشق، کشش دوطرفه و یک انتخاب عاطفی مهم.",
        "دو دلی، ناهماهنگی یا انتخاب نکردن."
    ),
    "ارابه": (
        "حرکت، جلو اومدن و تلاش برای رسیدن به خواسته.",
        "توقف، بی‌برنامگی و نداشتن کنترل روی شرایط."
    ),
    "قدرت": (
        "علاقه عمیق، صبر و کنترل احساسات.",
        "ضعف در تصمیم‌گیری یا ناتوانی در کنترل واکنش‌ها."
    ),
    "گوشه‌نشین": (
        "فاصله گرفتن، فکر کردن و خلوت کردن با خود.",
        "انزوای طولانی، فرار از گفتگو و دوری بیش از حد."
    ),
    "چرخ سرنوشت": (
        "تغییر شرایط، اتفاق غیرمنتظره و چرخیدن ورق.",
        "تکرار اتفاقات قدیمی و گیر کردن در یک چرخه."
    ),
    "عدالت": (
        "روشن شدن حقیقت، انصاف و نتیجه رفتارها.",
        "بی‌انصافی، قضاوت اشتباه و قبول نکردن مسئولیت."
    ),
    "مرد آویخته": (
        "توقف موقت، انتظار و نیاز به تغییر دیدگاه.",
        "بلاتکلیفی طولانی و معطل نگه داشتن یک موضوع."
    ),
    "مرگ": (
        "پایان یک مرحله و شروع یک تغییر اساسی.",
        "چسبیدن به گذشته و نپذیرفتن پایان یک وضعیت."
    ),
    "اعتدال": (
        "آرام شدن اوضاع، تعادل و درست شدن تدریجی شرایط.",
        "بی‌تعادلی، افراط و ناهماهنگی."
    ),
    "شیطان": (
        "کشش شدید، وابستگی، وسوسه و رابطه‌ای که رها کردنش سخته.",
        "تلاش برای رهایی از وابستگی یا یک ارتباط ناسالم."
    ),
    "برج": (
        "فرو ریختن شرایط قبلی و آشکار شدن یک حقیقت.",
        "فرار از تغییر ضروری و نادیده گرفتن یک مشکل."
    ),
    "ستاره": (
        "امید، آرامش، ترمیم و بهتر شدن شرایط.",
        "ناامیدی، خستگی و سخت شدن اعتماد دوباره."
    ),
    "ماه": (
        "ابهام، شک، ترس و احساساتی که هنوز روشن نیستند.",
        "کم شدن ابهام و بیرون اومدن از ترس‌های ذهنی."
    ),
    "خورشید": (
        "خوشحالی، وضوح، نتیجه مثبت و روشن شدن حقیقت.",
        "خوش‌بینی بیش از حد یا نتیجه‌ای که هنوز کامل نشده."
    ),
    "داوری": (
        "برگشت یک موضوع قدیمی و فرصتی برای تعیین تکلیف.",
        "فرار از تصمیم و نپذیرفتن اشتباهات گذشته."
    ),
    "جهان": (
        "تکمیل یک مسیر، رسیدن به نتیجه و بسته شدن یک چرخه.",
        "پایان ناتمام و موضوعی که هنوز تکلیفش روشن نشده."
    )
}


SUIT_DATA = {
    "جام": {
        "theme": "احساسات و عشق",
        "positive": "علاقه، محبت و نزدیک شدن",
        "negative": "دلخوری، سردی و آشفتگی احساسی"
    },
    "شمشیر": {
        "theme": "فکر و ارتباط",
        "positive": "گفتگوی روشن و تصمیم جدی",
        "negative": "فکر زیاد، بحث و حرف‌های ناگفته"
    },
    "چوبدست": {
        "theme": "کشش و اشتیاق",
        "positive": "حرکت، هیجان و اقدام",
        "negative": "عجله، بی‌ثباتی و رفتارهای ناگهانی"
    },
    "سکه": {
        "theme": "ثبات و عمل",
        "positive": "تعهد، تلاش و رفتار قابل اتکا",
        "negative": "کندی، بی‌عملی و نبود امنیت"
    }
}


RANK_DATA = {
    "آس": ("شروع تازه و یک فرصت جدید", "فرصتی که هنوز جدی گرفته نشده"),
    "دو": ("انتخاب و هماهنگی", "دو دلی و ناتوانی در انتخاب"),
    "سه": ("رشد و پیشرفت تدریجی", "دخالت عوامل مختلف و ناهماهنگی"),
    "چهار": ("ثبات و موندن پای تصمیم", "رکود و ترس از تغییر"),
    "پنج": ("عبور از یک مشکل", "دعوا، اختلاف و دلخوری"),
    "شش": ("بهبود شرایط و حرکت رو به جلو", "گیر کردن در خاطرات و گذشته"),
    "هفت": ("صبر و بررسی ارزش ادامه دادن", "خستگی از انتظار و تردید"),
    "هشت": ("سرعت گرفتن اتفاقات و تلاش", "تأخیر و گیر افتادن"),
    "نه": ("نزدیک شدن به نتیجه", "تنهایی و رضایت نداشتن"),
    "ده": ("تکمیل یک مرحله", "فشار زیاد و پایان سخت"),
    "سرباز": ("خبر، پیام و شروع یک ارتباط", "رفتار خام و پیام نامشخص"),
    "شوالیه": ("اقدام، پیگیری و جلو اومدن", "رفتار ناپایدار و وعده بدون عمل"),
    "ملکه": ("بلوغ عاطفی و توجه", "حساسیت زیاد و وابستگی"),
    "شاه": ("تصمیم جدی و مسئولیت‌پذیری", "خشکی، غرور و کنترل‌گری")
}


TAROT_RANKS = list(RANK_DATA.keys())
TAROT_SUITS = list(SUIT_DATA.keys())


POSITIONS_3 = [
    {"name": "گذشته", "description": "چیزی که قبلاً بین شما گذشته."},
    {"name": "حال", "description": "وضعیتی که الان در اون قرار دارید."},
    {"name": "آینده", "description": "مسیر احتمالی‌ای که در ادامه پیش روتونه."}
]


POSITIONS_5 = [
    {"name": "وضعیت فعلی", "description": "اصل ماجرایی که الان در جریانه."},
    {"name": "ریشه و گذشته", "description": "اتفاقی که باعث رسیدن به این وضعیت شده."},
    {"name": "مانع اصلی", "description": "چیزی که جلوی رسیدن به خواسته رو گرفته."},
    {"name": "مسیر پیش رو", "description": "اتفاق یا تغییری که در ادامه مطرح می‌شه."},
    {"name": "نتیجه احتمالی", "description": "سرانجام مسیر با شرایط فعلی."}
]


# ---------------- INTENT DETECTION ----------------

INTENT_KEYWORDS = {
    "breakup": [
        "کات", "قطع رابطه", "جدا", "جدایی", "اکس",
        "رابطه قبلی", "رابطه گذشته", "برگشتن", "برمیگرده",
        "برمی گرده", "بازگشت", "آشتی", "ترک کرد",
        "برمیگرده؟", "برمیگردیم"
    ],
    "feelings": [
        "احساس", "حسش", "دوستم داره", "علاقه داره",
        "فکرش", "فکر میکنه", "فکر می کنه", "ذهنش",
        "قلبش", "ازم خوشش", "به من فکر"
    ],
    "crush": [
        "کراش", "کسی که دوستش دارم", "ازش خوشم",
        "علاقه یک طرفه", "علاقه‌مند", "پسندیدن"
    ],
    "relationship": [
        "رابطه", "پارتنر", "دوست دختر", "دوست پسر",
        "نامزد", "همسر", "ازدواج", "عشق"
    ],
    "career": [
        "کار", "شغل", "استخدام", "مصاحبه",
        "شغلی", "حرفه", "دانشگاه", "تحصیل", "کنکور"
    ],
    "money": [
        "پول", "مالی", "درآمد", "ثروت",
        "سرمایه", "خرید", "اقتصادی"
    ],
    "decision": [
        "تصمیم", "انتخاب", "انجام بدم", "انجام دهم",
        "درست است", "درسته", "کدوم راه", "چه کار کنم"
    ],
    "future": [
        "آینده", "اتفاق", "ماه بعد", "سال بعد",
        "به زودی", "سرنوشت", "چه میشه", "چی میشه"
    ]
}


INTENT_NAMES = {
    "breakup": "رابطه گذشته و احتمال برگشت",
    "feelings": "احساسات طرف مقابل",
    "crush": "کراش و علاقه",
    "relationship": "رابطه عاطفی",
    "career": "کار و تحصیل",
    "money": "مسائل مالی",
    "decision": "تصمیم و انتخاب",
    "future": "آینده",
    "general": "موضوع عمومی"
}


def detect_intent(intent):
    text = intent.lower()
    scores = {}

    for category, keywords in INTENT_KEYWORDS.items():
        scores[category] = sum(
            1 for word in keywords if word in text
        )

    if scores["breakup"] > 0:
        return "breakup"

    best = max(scores, key=scores.get)

    if scores[best] == 0:
        return "general"

    return best


# ---------------- BUILD DECK ----------------

def create_tarot_deck():
    deck = []

    for name, meanings in MAJOR_CARDS.items():
        deck.append({
            "name": name,
            "type": "major",
            "meaning": meanings[0],
            "reversed_meaning": meanings[1],
            "suit": None,
            "rank": None
        })

    for suit in TAROT_SUITS:
        for rank in TAROT_RANKS:
            deck.append({
                "name": f"{rank} {suit}",
                "type": "minor",
                "meaning": None,
                "reversed_meaning": None,
                "suit": suit,
                "rank": rank
            })

    return deck


# ============================================================
# NEW TAROT INTERPRETATION ENGINE
# ============================================================

def get_card_meaning(card, reversed_card):
    if card["type"] == "major":
        if reversed_card:
            return card["reversed_meaning"]
        return card["meaning"]

    suit = SUIT_DATA[card["suit"]]
    rank = RANK_DATA[card["rank"]]

    if reversed_card:
        return f"{rank[1]}؛ موضوع اصلی این کارت {suit['negative']} است."

    return f"{rank[0]}؛ موضوع اصلی این کارت {suit['positive']} است."


def card_tone(card):
    if card["reversed"]:
        return "منفی"

    if card["type"] == "major":
        return "مثبت"

    if card["suit"] == "جام":
        return "احساسی"

    if card["suit"] == "شمشیر":
        return "ذهنی"

    if card["suit"] == "چوبدست":
        return "فعال"

    return "عملی"


def relationship_card_message(card):
    name = card["name"]
    reversed_card = card["reversed"]

    if card["type"] == "major":
        meaning = get_card_meaning(card, reversed_card)
        return f"{meaning}"

    suit = card["suit"]
    rank = card["rank"]

    positive, negative = RANK_DATA[rank]

    if suit == "جام":
        if reversed_card:
            return f"اینجا احساسات به‌هم‌ریخته‌ست. {negative} و احتمال دلخوری یا سرد شدن وجود داره."
        return f"احساسات نقش اصلی رو دارن. {positive} و این کارت از درگیری عاطفی حرف می‌زنه."

    if suit == "شمشیر":
        if reversed_card:
            return f"ذهن طرف شلوغه و حرف‌های زیادی ناگفته مونده. {negative}"
        return f"اینجا مسئله اصلی فکر و تصمیمه. {positive}"

    if suit == "چوبدست":
        if reversed_card:
            return f"کشش ممکنه وجود داشته باشه، ولی رفتار ثبات نداره. {negative}"
        return f"بینتون انرژی و کشش دیده می‌شه. {positive}"

    if reversed_card:
        return f"حرف از ثبات نیست؛ رفتار عملی ضعیفه. {negative}"

    return f"این کارت بیشتر از حرف، عمل و جدیت می‌گه. {positive}"


def make_card_reading(card, position, category, reversed_card):
    name = card["name"]
    orientation = "معکوس" if reversed_card else "مستقیم"

    if category in ["breakup", "feelings", "crush", "relationship"]:
        meaning = relationship_card_message(card)
    else:
        meaning = get_card_meaning(card, reversed_card)

    position_text = {
        "گذشته": "این کارت داره از چیزی می‌گه که قبلاً اتفاق افتاده و هنوز اثرش باقی مونده.",
        "حال": "این کارت وضعیت الان رو نشون می‌ده؛ یعنی چیزی که همین حالا وسط ماجراست.",
        "آینده": "این کارت مسیر احتمالی بعدی رو نشون می‌ده.",
        "وضعیت فعلی": "این کارت اصل ماجرای الان رو نشون می‌ده.",
        "ریشه و گذشته": "اینجا باید دنبال دلیل اتفاقات فعلی بگردیم.",
        "مانع اصلی": "این کارت همون چیزیه که داره جلوی رسیدن به نتیجه رو می‌گیره.",
        "مسیر پیش رو": "این کارت می‌گه در ادامه چه اتفاق یا تغییری می‌تونه مطرح بشه.",
        "نتیجه احتمالی": "این کارت مهم‌ترین نشونه برای فهمیدن سرانجام این چیدمانه."
    }

    return (
        f"🃏 {name} | {position}\n"
        f"وضعیت کارت: {orientation}\n\n"
        f"{position_text.get(position, '')}\n\n"
        f"{meaning}"
    )


# ---------------- CARD COMBINATIONS ----------------

CARD_PAIRS = {
    frozenset(["عاشقان", "شیطان"]):
        "این ترکیب از یه کشش خیلی شدید حرف می‌زنه؛ اما حواست باشه، هر کششی عشق واقعی نیست. ممکنه وابستگی، حسادت یا رابطه‌ای پر از بالا و پایین بینتون وجود داشته باشه.",

    frozenset(["ماه", "خورشید"]):
        "یه موضوع مبهم بالاخره روشن می‌شه. چیزی که تا الان نمی‌دونستی یا درست متوجهش نشده بودی، می‌تونه خودش رو نشون بده.",

    frozenset(["برج", "ستاره"]):
        "یه اتفاق یا شکست می‌تونه مسیر رو عوض کرده باشه، ولی بعد از اون هنوز فرصت ترمیم و شروع دوباره وجود داره.",

    frozenset(["مرگ", "جهان"]):
        "این ترکیب از بسته شدن یه فصل مهم حرف می‌زنه. چیزی دیگه قرار نیست دقیقاً مثل قبل ادامه پیدا کنه.",

    frozenset(["گوشه‌نشین", "عاشقان"]):
        "احساس در کنار فاصله دیده می‌شه. انگار علاقه یا انتخاب عاطفی وجود داره، ولی یکی از طرفین خودش رو عقب کشیده.",

    frozenset(["داوری", "عاشقان"]):
        "یه انتخاب عاطفی از گذشته دوباره اهمیت پیدا می‌کنه. ممکنه فرصتی برای تعیین تکلیف یا بررسی دوباره این ارتباط پیش بیاد.",

    frozenset(["جادوگر", "ارابه"]):
        "این ترکیب از اقدام جدی حرف می‌زنه. کسی که تا الان فقط فکر می‌کرده، ممکنه بالاخره دست به کار بشه.",

    frozenset(["عدالت", "ماه"]):
        "یه حقیقت پشت ابهام‌ها پنهانه. تا وقتی واقعیت روشن نشه، نمی‌شه تصمیم درستی گرفت.",

    frozenset(["قدرت", "شیطان"]):
        "کشش خیلی زیاده، ولی کنترل این احساسات آسون نیست. ممکنه یه نفر با وجود اینکه می‌دونه این ارتباط براش دردسر داره، هنوز نتونه ازش دل بکنه.",

    frozenset(["چرخ سرنوشت", "برج"]):
        "یه تغییر غیرمنتظره در راهه؛ چیزی که ممکنه برنامه قبلی رو به‌هم بزنه و مسیر رو عوض کنه.",

    frozenset(["ستاره", "خورشید"]):
        "ترکیب خیلی امیدوارکننده‌ایه؛ بعد از یه دوره سخت، احتمال روشن شدن شرایط و بهتر شدن اوضاع وجود داره.",

    frozenset(["داوری", "شش جام"]):
        "گذشته هنوز حرف برای گفتن داره. یه خاطره یا ارتباط قدیمی ممکنه دوباره مطرح بشه و نیاز به تعیین تکلیف پیدا کنه."
}


def get_pair_interpretations(cards):
    results = []

    for i in range(len(cards)):
        for j in range(i + 1, len(cards)):
            first = cards[i]["name"]
            second = cards[j]["name"]

            pair = frozenset([first, second])

            if pair in CARD_PAIRS:
                results.append(CARD_PAIRS[pair])

    return results


def get_suit_dominance(cards):
    suits = [
        card["suit"]
        for card in cards
        if card["type"] == "minor"
    ]

    if not suits:
        return None

    counts = {
        suit: suits.count(suit)
        for suit in set(suits)
    }

    dominant = max(counts, key=counts.get)

    if counts[dominant] < 2:
        return None

    messages = {
        "جام": "تعداد جام‌ها زیاده؛ پس این فال بیشتر از هر چیزی درباره احساسات، دلتنگی، علاقه و مسائل قلبیه.",
        "شمشیر": "شمشیرها غالبن؛ یعنی فکر و خیال، حرف‌های نگفته، سوءتفاهم یا تصمیم‌های سخت نقش مهمی دارن.",
        "چوبدست": "چوبدست‌ها بیشترن؛ یعنی کشش، هیجان، اشتیاق و احتمال حرکت یا اقدام پررنگه.",
        "سکه": "سکه‌ها غالبن؛ یعنی اینجا حرف اصلی درباره ثبات، جدیت و رفتار واقعی آدم‌هاست."
    }

    return messages[dominant]


def get_major_arcana_analysis(cards):
    count = sum(
        1 for card in cards
        if card["type"] == "major"
    )

    if count == 0:
        return "کارت‌های این فال بیشتر درباره اتفاقات روزمره و رفتارهای معمولی حرف می‌زنن؛ نه یه تغییر خیلی بزرگ."

    if count == 1:
        return "یه کارت مهم از آرکانای کبیر داری؛ یعنی یک موضوع اصلی در این ماجرا تأثیر زیادی گذاشته."

    if count == 2:
        return "دو کارت آرکانای کبیر نشون می‌دن این موضوع برات اهمیت زیادی داره و احتمالاً با یه اتفاق ساده حل نمی‌شه."

    return "تعداد کارت‌های آرکانای کبیر بالاست؛ این یعنی موضوع وارد یه مرحله مهم شده و تغییرات جدی‌تری می‌تونه در پیش باشه."


# ---------------- DIRECT TAROT STORY ----------------

def get_relationship_verdict(cards, category):
    reversed_count = sum(1 for c in cards if c["reversed"])
    positive_count = len(cards) - reversed_count

    if len(cards) == 3:
        past, present, future = cards
        outcome = future
        obstacle = present
    else:
        current, root, obstacle, path, outcome = cards

    outcome_bad = outcome["reversed"]
    outcome_name = outcome["name"]

    if category == "breakup":
        if outcome_bad and obstacle["reversed"]:
            return (
                "ببین، این فال بیشتر از برگشت، از گیر کردن توی گذشته حرف می‌زنه. "
                "هنوز ممکنه خاطره یا احساس باقی مونده باشه، ولی این به معنی برگشتن طرف نیست. "
                "با وضعیت فعلی، احتمال اینکه دوباره یه رابطه درست و حسابی شکل بگیره ضعیفه. "
                "اگر هم ارتباطی برقرار بشه، تا وقتی دلیل جدایی حل نشده باشه، احتمال تکرار همون داستان زیاده."
            )

        if not outcome_bad and not obstacle["reversed"]:
            return (
                "ببین، اینجا راه کاملاً بسته نیست. کارت نتیجه نشونه مثبتی داره و احتمال باز شدن دوباره ارتباط دیده می‌شه. "
                "اما برگشت فقط وقتی ارزش داره که این بار رفتارها فرق کنن. "
                "صرف دلتنگی یا یه پیام، رابطه رو درست نمی‌کنه."
            )

        if outcome_bad:
            return (
                "راستش فعلاً نشونه محکمی برای برگشت موفق دیده نمی‌شه. "
                "ممکنه هنوز چیزی از این رابطه باقی مونده باشه، اما یه مانع جدی سر راهه. "
                "اگر کسی قدمی برنداره یا مشکل قبلی حل نشه، این فاصله احتمالاً ادامه پیدا می‌کنه."
            )

        return (
            "این فال احتمال دوباره مطرح شدن این ارتباط رو رد نمی‌کنه. "
            "یه راه برای نزدیک شدن وجود داره، ولی هنوز همه‌چیز قطعی نیست. "
            "مهم‌ترین مسئله اینه که این بار یکی از شما باید به‌جای سکوت، تکلیفش رو روشن کنه."
        )

    if category == "feelings":
        if outcome_bad:
            return (
                "ببین، ممکنه یه حسی وجود داشته باشه، اما طرف فعلاً نشون دادن یا دنبال کردنش رو انتخاب نکرده. "
                "این فال بیشتر از احساس پنهان و تردید حرف می‌زنه تا یه اقدام جدی. "
                "پس فقط به این امید که شاید دوستت داشته باشه، منتظر رفتار مشخصی نمون."
            )

        return (
            "اینجا نشونه‌های مثبتی از توجه و کشش دیده می‌شه. "
            "احتمالاً این ارتباط برای طرف کاملاً بی‌اهمیت نیست. "
            "ولی فرق زیادی هست بین اینکه کسی بهت فکر کنه و اینکه واقعاً برای داشتن رابطه قدم برداره."
        )

    if category == "crush":
        if outcome_bad:
            return (
                "جذابیت یا کنجکاوی ممکنه وجود داشته باشه، ولی فعلاً نشونه محکمی از جلو اومدن دیده نمی‌شه. "
                "احتمال داره این علاقه در همین حد باقی بمونه، مگر اینکه شرایط تغییر کنه."
            )

        return (
            "این فال برای نزدیک شدن نشونه‌های بدی نداره. "
            "احتمال توجه بیشتر یا شروع ارتباط وجود داره. "
            "ولی هنوز نباید یه نگاه یا رفتار کوچیک رو با علاقه جدی اشتباه گرفت."
        )

    if category == "relationship":
        if outcome_bad:
            return (
                "رک بگم، این رابطه با همین وضعیت فعلی به نتیجه خوبی نمی‌رسه. "
                "مشکل اصلی فقط کمبود احساس نیست؛ یه مسئله حل‌نشده بینتونه که داره رابطه رو فرسوده می‌کنه. "
                "اگر هر دو طرف تغییر واقعی ایجاد نکنن، ادامه دادن همین مسیر فایده زیادی نداره."
            )

        return (
            "این رابطه هنوز ظرفیت بهتر شدن و جدی‌تر شدن رو داره. "
            "نشونه‌هایی از علاقه و امکان ساختن دیده می‌شه، ولی باید حرف و عمل با هم یکی باشن. "
            "اگر هر دو نفر پای رابطه بمونن، می‌تونه مسیر خوبی پیدا کنه."
        )

    if category == "career":
        if outcome_bad:
            return (
                "این مسیر فعلاً اون‌قدرها هموار نیست. احتمال تأخیر یا مانع وجود داره و بهتره بدون برنامه جلو نری. "
                "نتیجه گرفتن ممکنه زمان بیشتری بخواد."
            )

        return (
            "این مسیر ظرفیت نتیجه دادن داره. اگر پیگیر بمونی و فرصت‌ها رو جدی بگیری، احتمال پیشرفت خوبه. "
            "فقط منتظر شانس نباش؛ اقدام خودت تعیین‌کننده‌ست."
        )

    if category == "money":
        if outcome_bad:
            return (
                "از نظر مالی فعلاً باید محتاط باشی. این فال نشونه‌ای از ثبات سریع نمی‌ده و تصمیم عجولانه می‌تونه دردسر درست کنه."
            )

        return (
            "برای بهتر شدن وضعیت مالی نشونه‌های مثبتی دیده می‌شه، به‌خصوص اگر با برنامه و حساب‌شده جلو بری."
        )

    if category == "decision":
        if outcome_bad:
            return (
                "جواب این فال بیشتر به احتیاط نزدیکه. الان زمان تصمیم عجولانه نیست؛ یه بخش مهم از ماجرا هنوز روشن نشده."
            )

        return (
            "کفه ترازو به سمت جلو رفتن سنگین‌تره. اگر اطلاعات کافی داری و از پیامد انتخابت خبر داری، این مسیر می‌تونه نتیجه خوبی داشته باشه."
        )

    if category == "future":
        if outcome_bad:
            return (
                "آینده نزدیک احتمالاً با کمی تأخیر یا پیچیدگی همراهه. قرار نیست همه‌چیز دقیقاً طبق انتظار پیش بره، ولی هنوز امکان تغییر مسیر وجود داره."
            )

        return (
            "مسیر پیش رو نشونه‌های امیدوارکننده‌ای داره. احتمال تغییر مثبت وجود داره، به‌خصوص اگر فرصت‌ها رو از دست ندی."
        )

    if outcome_bad:
        return (
            "در مجموع این فال بیشتر از مانع و بلاتکلیفی حرف می‌زنه. "
            "یه مسئله هنوز حل نشده و تا وقتی تکلیفش مشخص نشه، نتیجه دلخواه به‌راحتی به دست نمیاد."
        )

    return (
        "در مجموع نشونه‌های مثبتی در این چیدمان هست. "
        "شرایط ظرفیت بهتر شدن داره، ولی نتیجه نهایی به تصمیم‌ها و رفتارهای بعدی بستگی داره."
    )


def make_tarot_summary(cards, count, intent):
    category = detect_intent(intent)

    lines = []

    lines.append(f"🔮 نیتت: {intent}")

    # تفسیر جایگاه‌ها با زبان ساده
    lines.append("━━━━━━━━━━━━━━")
    lines.append("🔍 داستانی که کارت‌ها تعریف می‌کنن:")

    if count == 3:
        past, present, future = cards

        lines.append(
            f"گذشته ({past['name']}): "
            f"{relationship_card_message(past) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(past, past['reversed'])}"
        )

        lines.append(
            f"حال ({present['name']}): "
            f"{relationship_card_message(present) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(present, present['reversed'])}"
        )

        lines.append(
            f"آینده ({future['name']}): "
            f"{relationship_card_message(future) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(future, future['reversed'])}"
        )

    else:
        current, root, obstacle, path, outcome = cards

        lines.append(
            f"وضعیت الان ({current['name']}): "
            f"{relationship_card_message(current) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(current, current['reversed'])}"
        )

        lines.append(
            f"ریشه ماجرا ({root['name']}): "
            f"{relationship_card_message(root) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(root, root['reversed'])}"
        )

        lines.append(
            f"مانع اصلی ({obstacle['name']}): "
            f"{relationship_card_message(obstacle) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(obstacle, obstacle['reversed'])}"
        )

        lines.append(
            f"مسیر پیش رو ({path['name']}): "
            f"{relationship_card_message(path) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(path, path['reversed'])}"
        )

        lines.append(
            f"نتیجه احتمالی ({outcome['name']}): "
            f"{relationship_card_message(outcome) if category in ['breakup', 'feelings', 'crush', 'relationship'] else get_card_meaning(outcome, outcome['reversed'])}"
        )

    # ترکیب کارت‌ها
    pair_results = get_pair_interpretations(cards)

    if pair_results:
        lines.append("━━━━━━━━━━━━━━")
        lines.append("🔗 ترکیب کارت‌ها:")

        for result in pair_results:
            lines.append(result)

    # خال غالب
    suit_analysis = get_suit_dominance(cards)

    if suit_analysis:
        lines.append("━━━━━━━━━━━━━━")
        lines.append("✨ حال و هوای کلی فال:")
        lines.append(suit_analysis)

    # آرکانای کبیر
    lines.append(get_major_arcana_analysis(cards))

    # نتیجه مستقیم
    lines.append("━━━━━━━━━━━━━━")
    lines.append("🫴🏻 حرف آخر:")

    lines.append(
        get_relationship_verdict(cards, category)
    )

    return "\n\n".join(lines)


# ============================================================
# TAROT READING
# ============================================================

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


async def tarot_reading(update, context):
    count = context.user_data["tarot_count"]
    intent = context.user_data["tarot_intent"]

    category = detect_intent(intent)

    deck = create_tarot_deck()
    selected = rng.sample(deck, count)

    positions = POSITIONS_3 if count == 3 else POSITIONS_5

    cards = []
    output = []

    output.append("🪽 فال تاروت تو")
    output.append(f"نیت: {intent}")
    output.append("━━━━━━━━━━━━━━")

    output.append("🃏 تفسیر کارت‌ها:")

    for i, card in enumerate(selected):
        reversed_card = rng.choice([True, False])

        card["reversed"] = reversed_card
        card["position"] = positions[i]["name"]

        cards.append(card)

        reading = make_card_reading(
            card,
            positions[i]["name"],
            category,
            reversed_card
        )

        output.append(reading)
        output.append("━━━━━━━━━━━━━━")

    summary = make_tarot_summary(
        cards,
        count,
        intent
    )

    output.append(summary)

    final_output = "\n\n".join(output)

    await send_long_message(
        update,
        final_output,
        reply_markup=MENU
    )

    context.user_data.clear()


# ============================================================
# MESSAGE HANDLER
# ============================================================

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    state = context.user_data.get("state")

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

    # تعداد دسته‌های پاسور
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

    # نیت پاسور
    if state == "intent":
        context.user_data["intent"] = text
        await ask_gender(update, context)
        return

    # جنسیت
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

    # انتخاب چیدمان تاروت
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
            "حالا نیتت رو بگو 💙\n\n"
            "مثلاً:\n"
            "احساسات طرف مقابل\n"
            "بازگشت رابطه کات‌شده\n"
            "کراش\n"
            "رابطه فعلی\n"
            "ازدواج\n"
            "آینده کاری\n"
            "مسائل مالی\n"
            "یا هر سؤال مشخص دیگه‌ای که داری."
        )
        return

    # نیت تاروت
    if state == "tarot_intent":
        context.user_data["tarot_intent"] = text
        await tarot_reading(update, context)
        return

    await update.message.reply_text(
        "از منوی پایین یکی از پنل‌ها رو انتخاب کن.",
        reply_markup=MENU
    )


# ============================================================
# MAIN
# ============================================================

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

    logger.info("Bot is starting...")

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path=TOKEN,
        webhook_url=f"{EXTERNAL_URL.rstrip('/')}/{TOKEN}"
    )


if __name__ == "__main__":
    main()
