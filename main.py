import os
import sqlite3
import telebot
from telebot import types

# =====================================
# LOVE MATCH BOT PRO
# KHMER + ENGLISH
# =====================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "9282536303:AAEFOhswCEL3iKYO6W6t90bsyxEIntrrCM0")

if BOT_TOKEN == "YOUR_BOT_TOKEN":
    raise ValueError("Please set BOT_TOKEN environment variable!")

bot = telebot.TeleBot(BOT_TOKEN)

DB = "love_match.db"

states = {}
searching = {}

# =====================================
# DATABASE
# =====================================

def connect():
    return sqlite3.connect(DB, timeout=20)


def setup():
    db = connect()
    c = db.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        age INTEGER,
        gender TEXT,
        looking TEXT,
        city TEXT,
        bio TEXT,
        photo TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS likes (
        sender INTEGER,
        receiver INTEGER,
        UNIQUE(sender, receiver)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        user1 INTEGER,
        user2 INTEGER,
        UNIQUE(user1, user2)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS blocks (
        blocker INTEGER,
        blocked INTEGER,
        UNIQUE(blocker, blocked)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reporter INTEGER,
        reported INTEGER,
        reason TEXT
    )
    """)

    db.commit()
    db.close()


setup()


# =====================================
# DATABASE FUNCTIONS
# =====================================

def get_user(uid):
    db = connect()
    c = db.cursor()

    c.execute(
        "SELECT * FROM users WHERE user_id=?",
        (uid,)
    )

    result = c.fetchone()
    db.close()

    return result


def save_user(uid, data, photo):
    db = connect()
    c = db.cursor()

    c.execute("""
    INSERT OR REPLACE INTO users
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        uid,
        data["name"],
        data["age"],
        data["gender"],
        data["looking"],
        data["city"],
        data["bio"],
        photo
    ))

    db.commit()
    db.close()


def is_blocked(uid, target):
    db = connect()
    c = db.cursor()

    c.execute("""
    SELECT 1 FROM blocks
    WHERE (blocker=? AND blocked=?)
    OR (blocker=? AND blocked=?)
    """, (uid, target, target, uid))

    result = c.fetchone()
    db.close()

    return result is not None


def is_matched(uid, target):
    db = connect()
    c = db.cursor()

    c.execute("""
    SELECT 1 FROM matches
    WHERE (user1=? AND user2=?)
    OR (user1=? AND user2=?)
    """, (uid, target, target, uid))

    result = c.fetchone()
    db.close()

    return result is not None


# =====================================
# KEYBOARDS
# =====================================

def main_menu():

    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    kb.row(
        "👤 My Profile",
        "💗 Find Match"
    )

    kb.row(
        "🤝 Find Friends",
        "❤️ My Matches"
    )

    kb.row(
        "✏️ Edit Profile",
        "🗑️ Delete Profile"
    )

    kb.row(
        "ℹ️ Help"
    )

    return kb


def gender_menu():

    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )

    kb.row(
        "Male / ប្រុស",
        "Female / ស្រី"
    )

    kb.row(
        "Other / ផ្សេងៗ"
    )

    return kb


def looking_menu():

    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )

    kb.row(
        "Male / ប្រុស",
        "Female / ស្រី"
    )

    kb.row(
        "Everyone / ទាំងអស់"
    )

    return kb


def remove_keyboard():
    return types.ReplyKeyboardRemove()


# =====================================
# REGISTRATION
# =====================================

def register(uid):

    states[uid] = {
        "step": "name",
        "edit": False
    }

    bot.send_message(
        uid,
        "💕 Welcome to LOVE MATCH PRO!\n"
        "សូមស្វាគមន៍!\n\n"
        "👤 Enter your name:\n"
        "សូមបញ្ចូលឈ្មោះរបស់អ្នក:"
    )


def start_edit(uid):

    user = get_user(uid)

    if not user:
        return register(uid)

    states[uid] = {
        "step": "name",
        "edit": True,
        "old_photo": user[7]
    }

    bot.send_message(
        uid,
        "✏️ EDIT PROFILE\n\n"
        "Enter your new name:"
    )


# =====================================
# START
# =====================================

@bot.message_handler(commands=["start"])
def start(message):

    uid = message.from_user.id

    states.pop(uid, None)
    searching.pop(uid, None)

    if get_user(uid):

        bot.send_message(
            uid,
            "💕 Welcome back to LOVE MATCH PRO!\n"
            "សូមស្វាគមន៍មកវិញ!",
            reply_markup=main_menu()
        )

    else:
        register(uid)


# =====================================
# REGISTRATION HANDLER
# =====================================

@bot.message_handler(
    content_types=[
        "text",
        "photo",
        "video",
        "document",
        "voice",
        "sticker"
    ],
    func=lambda m: m.from_user.id in states
)
def state_handler(message):

    uid = message.from_user.id

    state = states[uid]
    step = state["step"]

    value = message.text.strip() if message.text else ""

    # CANCEL

    if value == "/cancel":

        states.pop(uid, None)

        return bot.send_message(
            uid,
            "❌ Cancelled.",
            reply_markup=main_menu()
        )

    # CHAT MODE

    if step == "chat":

        target = state["target"]

        if not is_matched(uid, target):
            states.pop(uid, None)

            return bot.send_message(
                uid,
                "Chat unavailable."
            )

        if is_blocked(uid, target):
            states.pop(uid, None)

            return bot.send_message(
                uid,
                "🚫 Chat unavailable."
            )

        if value.startswith("/"):
            return

        try:

            bot.copy_message(
                target,
                uid,
                message.message_id
            )

            bot.send_message(
                uid,
                "✅ Message sent!"
            )

        except Exception:

            bot.send_message(
                uid,
                "❌ Unable to send message."
            )

        return

    # NAME

    if step == "name":

        if not value or len(value) > 40:
            return bot.send_message(
                uid,
                "Enter a valid name (1-40 characters)."
            )

        state["name"] = value
        state["step"] = "age"

        bot.send_message(
            uid,
            "🎂 Enter your age:"
        )

    # AGE

    elif step == "age":

        try:
            age = int(value)

            if age < 18 or age > 100:
                return bot.send_message(
                    uid,
                    "🔞 This bot is for adults aged 18+ only."
                )

        except ValueError:

            return bot.send_message(
                uid,
                "Please enter a valid age."
            )

        state["age"] = age
        state["step"] = "gender"

        bot.send_message(
            uid,
            "🚻 Select your gender:",
            reply_markup=gender_menu()
        )

    # GENDER

    elif step == "gender":

        if value not in [
            "Male / ប្រុស",
            "Female / ស្រី",
            "Other / ផ្សេងៗ"
        ]:

            return bot.send_message(
                uid,
                "Please select a valid gender."
            )

        state["gender"] = value
        state["step"] = "looking"

        bot.send_message(
            uid,
            "💕 Who would you like to meet?",
            reply_markup=looking_menu()
        )

    # LOOKING FOR

    elif step == "looking":

        if value not in [
            "Male / ប្រុស",
            "Female / ស្រី",
            "Everyone / ទាំងអស់"
        ]:

            return bot.send_message(
                uid,
                "Please select a valid option."
            )

        state["looking"] = value
        state["step"] = "city"

        bot.send_message(
            uid,
            "📍 Enter your city:",
            reply_markup=remove_keyboard()
        )

    # CITY

    elif step == "city":

        if not value or len(value) > 60:
            return bot.send_message(
                uid,
                "Enter a valid city."
            )

        state["city"] = value
        state["step"] = "bio"

        bot.send_message(
            uid,
            "📝 Tell us about yourself:"
        )

    # BIO

    elif step == "bio":

        if len(value) > 300:
            return bot.send_message(
                uid,
                "Bio must be under 300 characters."
            )

        state["bio"] = value
        state["step"] = "photo"

        bot.send_message(
            uid,
            "📸 Send your profile photo.\n\n"
            "Or type SKIP to continue."
        )

    # PHOTO

    elif step == "photo":

        if message.content_type == "photo":

            photo = message.photo[-1].file_id

            complete_registration(
                uid,
                state,
                photo
            )

        elif value.upper() == "SKIP":

            photo = state.get("old_photo")

            complete_registration(
                uid,
                state,
                photo
            )

        else:

            bot.send_message(
                uid,
                "Send a photo or type SKIP."
            )


def complete_registration(uid, state, photo):

    save_user(uid, state, photo)

    states.pop(uid, None)

    bot.send_message(
        uid,
        "🎉 PROFILE SAVED SUCCESSFULLY!\n\n"
        "💕 Welcome to LOVE MATCH PRO!",
        reply_markup=main_menu()
    )


# =====================================
# MY PROFILE
# =====================================

@bot.message_handler(
    func=lambda m: m.text == "👤 My Profile"
)
def profile(message):

    uid = message.from_user.id

    user = get_user(uid)

    if not user:
        return register(uid)

    text = (
        f"👤 Name: {user[1]}\n"
        f"🎂 Age: {user[2]}\n"
        f"🚻 Gender: {user[3]}\n"
        f"💕 Looking for: {user[4]}\n"
        f"📍 City: {user[5]}\n"
        f"📝 Bio: {user[6]}"
    )

    if user[7]:

        bot.send_photo(
            uid,
            user[7],
            caption=text,
            reply_markup=main_menu()
        )

    else:

        bot.send_message(
            uid,
            text,
            reply_markup=main_menu()
        )


# =====================================
# EDIT PROFILE
# =====================================

@bot.message_handler(
    func=lambda m: m.text == "✏️ Edit Profile"
)
def edit_profile(message):

    start_edit(message.from_user.id)


# =====================================
# FIND PERSON
# =====================================

def find_person(uid, mode):

    user = get_user(uid)

    if not user:
        return None

    db = connect()
    c = db.cursor()

    c.execute("""
    SELECT * FROM users

    WHERE user_id != ?

    AND NOT EXISTS (
        SELECT 1 FROM blocks
        WHERE
        (blocker=? AND blocked=users.user_id)
        OR
        (blocker=users.user_id AND blocked=?)
    )

    AND NOT EXISTS (
        SELECT 1 FROM likes
        WHERE sender=? AND receiver=users.user_id
    )

    ORDER BY RANDOM()
    """, (uid, uid, uid, uid))

    candidates = c.fetchall()

    db.close()

    for person in candidates:

        if mode == "dating":

            # Gender preference

            if (
                user[4] != "Everyone / ទាំងអស់"
                and person[3] != user[4]
            ):
                continue

            if (
                person[4] != "Everyone / ទាំងអស់"
                and person[4] != user[3]
            ):
                continue

        return person

    return None


# =====================================
# SHOW PERSON
# =====================================

def show_person(uid, mode):

    person = find_person(uid, mode)

    if not person:

        searching.pop(uid, None)

        return bot.send_message(
            uid,
            "😢 No more profiles found.\n"
            "មិនទាន់មាន Profile ថ្មីទេ។",
            reply_markup=main_menu()
        )

    searching[uid] = (
        person[0],
        mode
    )

    text = (
        f"💕 {person[1]}\n"
        f"🎂 Age: {person[2]}\n"
        f"🚻 Gender: {person[3]}\n"
        f"📍 City: {person[5]}\n"
        f"📝 Bio: {person[6]}\n\n"
        "❤️ Do you like this person?"
    )

    kb = types.InlineKeyboardMarkup()

    kb.row(
        types.InlineKeyboardButton(
            "❤️ LIKE",
            callback_data=f"like:{person[0]}"
        ),
        types.InlineKeyboardButton(
            "👎 DISLIKE",
            callback_data=f"dislike:{person[0]}"
        )
    )

    kb.row(
        types.InlineKeyboardButton(
            "➡️ NEXT",
            callback_data=f"next:{person[0]}"
        )
    )

    kb.row(
        types.InlineKeyboardButton(
            "🚩 REPORT",
            callback_data=f"report:{person[0]}"
        )
    )

    if person[7]:

        bot.send_photo(
            uid,
            person[7],
            caption=text,
            reply_markup=kb
        )

    else:

        bot.send_message(
            uid,
            text,
            reply_markup=kb
        )


# =====================================
# SEARCH MENU
# =====================================

@bot.message_handler(
    func=lambda m: m.text in [
        "💗 Find Match",
        "🤝 Find Friends"
    ]
)
def search_handler(message):

    uid = message.from_user.id

    if not get_user(uid):
        return register(uid)

    mode = (
        "dating"
        if message.text == "💗 Find Match"
        else "friend"
    )

    show_person(uid, mode)


# =====================================
# LIKE / DISLIKE / NEXT / REPORT
# =====================================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith(
        ("like:", "dislike:", "next:", "report:")
    )
)
def action_handler(call):

    uid = call.from_user.id

    action, target_text = call.data.split(":")

    target = int(target_text)

    if uid not in searching:

        return bot.answer_callback_query(
            call.id,
            "Please search again."
        )

    current_target, mode = searching[uid]

    if current_target != target:

        return bot.answer_callback_query(
            call.id,
            "This profile is outdated."
        )

    if action == "next":

        bot.answer_callback_query(
            call.id,
            "Next profile"
        )

        show_person(uid, mode)
        return

    if action == "dislike":

        db = connect()
        c = db.cursor()

        c.execute(
            "INSERT OR IGNORE INTO likes VALUES (?,?)",
            (uid, target)
        )

        db.commit()
        db.close()

        bot.answer_callback_query(
            call.id,
            "Skipped."
        )

        show_person(uid, mode)
        return

    if action == "report":

        db = connect()
        c = db.cursor()

        c.execute(
            "INSERT INTO reports (reporter, reported, reason) VALUES (?, ?, ?)",
            (uid, target, "Reported from profile")
        )

        db.commit()
        db.close()

        bot.answer_callback_query(
            call.id,
            "Report submitted."
        )

        show_person(uid, mode)
        return

    # LIKE

    db = connect()
    c = db.cursor()

    c.execute(
        "INSERT OR IGNORE INTO likes VALUES (?,?)",
        (uid, target)
    )

    c.execute(
        "SELECT 1 FROM likes WHERE sender=? AND receiver=?",
        (target, uid)
    )

    mutual = c.fetchone()

    if mutual:

        a, b = sorted([uid, target])

        c.execute(
            "INSERT OR IGNORE INTO matches VALUES (?,?)",
            (a, b)
        )

    db.commit()
    db.close()

    bot.answer_callback_query(
        call.id,
        "❤️ Liked!"
    )

    if mutual:

        bot.send_message(
            uid,
            "🎉 IT'S A MATCH!\n"
            "អ្នកទាំងពីរបាន Match ហើយ! ❤️"
        )

        bot.send_message(
            target,
            "🎉 IT'S A MATCH!\n"
            "អ្នកទាំងពីរបាន Match ហើយ! ❤️"
        )

    show_person(uid, mode)


# =====================================
# MY MATCHES
# =====================================

@bot.message_handler(
    func=lambda m: m.text == "❤️ My Matches"
)
def my_matches(message):

    uid = message.from_user.id

    db = connect()
    c = db.cursor()

    c.execute("""
    SELECT user1,user2 FROM matches
    WHERE user1=? OR user2=?
    """, (uid, uid))

    results = c.fetchall()

    db.close()

    if not results:

        return bot.send_message(
            uid,
            "💔 No matches yet.",
            reply_markup=main_menu()
        )

    kb = types.InlineKeyboardMarkup()

    for a, b in results:

        other = b if a == uid else a

        person = get_user(other)

        if person:

            kb.add(
                types.InlineKeyboardButton(
                    f"💬 {person[1]}",
                    callback_data=f"chat:{other}"
                )
            )

    bot.send_message(
        uid,
        "❤️ YOUR MATCHES\n"
        "គូដែលអ្នកបាន Match:",
        reply_markup=kb
    )


# =====================================
# CHAT
# =====================================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith("chat:")
)
def chat_start(call):

    uid = call.from_user.id

    target = int(
        call.data.split(":")[1]
    )

    if not is_matched(uid, target):

        return bot.answer_callback_query(
            call.id,
            "You are not matched."
        )

    if is_blocked(uid, target):

        return bot.answer_callback_query(
            call.id,
            "Chat unavailable."
        )

    states[uid] = {
        "step": "chat",
        "target": target
    }

    bot.answer_callback_query(
        call.id,
        "Chat started!"
    )

    bot.send_message(
        uid,
        "💬 CHAT MODE\n\n"
        "Send your message.\n"
        "Type /cancel to stop."
    )


# =====================================
# BLOCK USER
# =====================================

@bot.message_handler(commands=["block"])
def block_user(message):

    parts = message.text.split()

    if len(parts) != 2 or not parts[1].isdigit():

        return bot.send_message(
            message.chat.id,
            "Usage: /block USER_ID"
        )

    uid = message.from_user.id

    target = int(parts[1])

    if uid == target or not get_user(target):

        return bot.send_message(
            uid,
            "Invalid user."
        )

    db = connect()
    c = db.cursor()

    c.execute(
        "INSERT OR IGNORE INTO blocks VALUES (?,?)",
        (uid, target)
    )

    # Remove existing match

    a, b = sorted([uid, target])

    c.execute(
        "DELETE FROM matches WHERE user1=? AND user2=?",
        (a, b)
    )

    db.commit()
    db.close()

    states.pop(uid, None)

    bot.send_message(
        uid,
        "🚫 User blocked successfully."
    )


# =====================================
# REPORT USER
# =====================================

@bot.message_handler(commands=["report"])
def report_user(message):

    parts = message.text.split(
        maxsplit=2
    )

    if len(parts) < 3 or not parts[1].isdigit():

        return bot.send_message(
            message.chat.id,
            "Usage: /report USER_ID reason"
        )

    uid = message.from_user.id

    target = int(parts[1])

    if uid == target or not get_user(target):

        return bot.send_message(
            uid,
            "Invalid user."
        )

    db = connect()
    c = db.cursor()

    c.execute("""
    INSERT INTO reports
    (reporter, reported, reason)
    VALUES (?, ?, ?)
    """, (
        uid,
        target,
        parts[2][:300]
    ))

    db.commit()
    db.close()

    bot.send_message(
        uid,
        "🚩 Report submitted successfully."
    )


# =====================================
# DELETE PROFILE
# =====================================

@bot.message_handler(
    func=lambda m: m.text == "🗑️ Delete Profile"
)
def delete_profile(message):

    uid = message.from_user.id

    kb = types.InlineKeyboardMarkup()

    kb.row(
        types.InlineKeyboardButton(
            "✅ YES, DELETE",
            callback_data="delete_yes"
        ),
        types.InlineKeyboardButton(
            "❌ CANCEL",
            callback_data="delete_no"
        )
    )

    bot.send_message(
        uid,
        "⚠️ Are you sure you want to delete your profile?\n\n"
        "ការលុបនេះនឹងលុប Profile របស់អ្នក។",
        reply_markup=kb
    )


@bot.callback_query_handler(
    func=lambda c: c.data in [
        "delete_yes",
        "delete_no"
    ]
)
def delete_callback(call):

    uid = call.from_user.id

    if call.data == "delete_no":

        return bot.answer_callback_query(
            call.id,
            "Cancelled."
        )

    db = connect()
    c = db.cursor()

    c.execute(
        "DELETE FROM users WHERE user_id=?",
        (uid,)
    )

    c.execute(
        "DELETE FROM likes WHERE sender=? OR receiver=?",
        (uid, uid)
    )

    c.execute(
        "DELETE FROM matches WHERE user1=? OR user2=?",
        (uid, uid)
    )

    c.execute(
        "DELETE FROM blocks WHERE blocker=? OR blocked=?",
        (uid, uid)
    )

    db.commit()
    db.close()

    states.pop(uid, None)
    searching.pop(uid, None)

    bot.answer_callback_query(
        call.id,
        "Profile deleted."
    )

    bot.send_message(
        uid,
        "🗑️ Profile deleted successfully.",
        reply_markup=types.ReplyKeyboardRemove()
    )


# =====================================
# HELP
# =====================================

@bot.message_handler(
    func=lambda m: m.text == "ℹ️ Help"
)
def help_message(message):

    text = """
💕 LOVE MATCH BOT PRO

COMMANDS:

/start - Start Bot
/cancel - Cancel Chat
/block USER_ID - Block User
/report USER_ID reason - Report User

FEATURES:

👤 Create Profile
✏️ Edit Profile
💗 Find Dating Match
🤝 Find Friends
❤️ Like / Dislike
🎉 Mutual Match
💬 Chat after Match
🚫 Block User
🚩 Report User
🗑️ Delete Profile

RULES:

🔞 Adults 18+ only.
❤️ Respect everyone.
🚫 No harassment.
🔐 Never share passwords.

សូមគោរពគ្នា និងរក្សាព័ត៌មានឯកជន។
"""

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu()
    )


# =====================================
# RUN BOT
# =====================================

print("💕 LOVE MATCH BOT PRO IS RUNNING!")

bot.infinity_polling(
    skip_pending=True,
    timeout=30,
    long_polling_timeout=30
)