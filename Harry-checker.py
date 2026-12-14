# language: Python, file: Harry-checker.py
import os
import sys
import json
import time
import html
import random
import urllib.parse
import sqlite3
import requests
import subprocess
import threading
import smtplib
import dns.resolver
from http.server import BaseHTTPRequestHandler, HTTPServer
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "colorama"])
        from colorama import Fore, Style, init
        init(autoreset=True)
    except Exception:
        class _Dummy:
            GREEN = RED = RESET_ALL = BRIGHT = ''
        Fore = Style = _Dummy()

fg_green = getattr(Fore, 'GREEN', '')
fg_red = getattr(Fore, 'RED', '')
reset = getattr(Style, 'RESET_ALL', '')
bold = getattr(Style, 'BRIGHT', '')

# ==================== CONFIG ====================
BOT_TOKEN = "9259416330:AAHNprqeloiL8p9FR7OnNaA-FXzYmqpfj3A"
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
ADMIN_ID = 8867173022
OWNER_NAME = "HARRY"
ADMIN_HANDLE = "@Haxxy9i"

UPI_ID = "paytmqr2810050501011qr9l6n8gekb@paytm"
UPI_NAME = "HARSHU"
START_IMAGE_URL = "https://kommodo.ai/i/mQBcZycchc7fToIBYJqr"

# DNS Fix
dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
dns.resolver.default_resolver.nameservers = ['8.8.8.8', '1.1.1.1']

SMTP_TIMEOUT = 15
HELO_DOMAIN = "example.com"

executor = ThreadPoolExecutor(max_workers=50)
processed_updates = set()

# ==================== DUMMY PORT 8080 SERVER ====================
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def start_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    try:
        server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
        server.serve_forever()
    except Exception:
        pass

threading.Thread(target=start_dummy_server, daemon=True).start()

# ==================== DATABASE ====================
DB_FILE = "harry_bot_database.db"

def init_db():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    credits INTEGER DEFAULT 0,
                    is_unlimited INTEGER DEFAULT 0,
                    unlimited_until INTEGER DEFAULT 0,
                    state TEXT DEFAULT '',
                    is_blocked INTEGER DEFAULT 0
                )''')
    conn.commit()
    conn.close()

init_db()

def get_user(user_id):
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    c.execute("SELECT credits, is_unlimited, state, unlimited_until, is_blocked FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, credits, is_unlimited, state, unlimited_until, is_blocked) VALUES (?, 0, 0, '', 0, 0)", (user_id,))
        conn.commit()
        user_data = (0, 0, '', 0, 0)
    else:
        user_data = row
    conn.close()
    
    if user_data[1] == 1 and user_data[3] > 0 and time.time() > user_data[3]:
        conn = sqlite3.connect(DB_FILE, timeout=10)
        c = conn.cursor()
        c.execute("UPDATE users SET is_unlimited = 0, unlimited_until = 0 WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()
        user_data = (user_data[0], 0, user_data[2], 0, user_data[4])

    return {
        "credits": user_data[0] if user_data[0] is not None else 0,
        "is_unlimited": bool(user_data[1]),
        "state": user_data[2] if user_data[2] is not None else '',
        "unlimited_until": user_data[3],
        "is_blocked": bool(user_data[4])
    }

def update_user_state(user_id, state):
    get_user(user_id)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    c.execute("UPDATE users SET state = ? WHERE user_id = ?", (state, user_id))
    conn.commit()
    conn.close()

def set_user_blocked(user_id, blocked):
    get_user(user_id)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    c.execute("UPDATE users SET is_blocked = ? WHERE user_id = ?", (1 if blocked else 0, user_id))
    conn.commit()
    conn.close()

def add_user_credits(user_id, amount, days=0):
    get_user(user_id)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    if amount == -1:
        if days > 0:
            until = int(time.time()) + (days * 24 * 60 * 60)
            c.execute("UPDATE users SET is_unlimited = 1, unlimited_until = ? WHERE user_id = ?", (until, user_id))
        else:
            c.execute("UPDATE users SET is_unlimited = 1, unlimited_until = 0 WHERE user_id = ?", (user_id,))
    else:
        c.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def deduct_user_credits(user_id, count):
    user = get_user(user_id)
    if user["is_unlimited"]:
        return True
    if user["credits"] >= count:
        conn = sqlite3.connect(DB_FILE, timeout=10)
        c = conn.cursor()
        c.execute("UPDATE users SET credits = credits - ? WHERE user_id = ?", (count, user_id))
        conn.commit()
        conn.close()
        return True
    return False

def get_all_users():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE is_blocked = 0")
    rows = c.fetchall()
    conn.close()
    return [row[0] for row in rows]

# ==================== SMTP CHECK LOGIC (503 FIX + TEXT + CODE) ====================
def get_mx(domain):
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx_records = sorted(answers, key=lambda r: r.preference)
        return [str(r.exchange).rstrip('.') for r in mx_records]
    except Exception:
        return []

def get_hi2_status(email):
    if "@" not in email:
        return "⚠️ <b>Invalid Email</b>"
    
    local, domain = email.rsplit("@", 1)
    mx_list = get_mx(domain)
    if not mx_list:
        return "⚠️ <b>No MX Record</b>"
    
    mx = mx_list[0]
    attempts = 5
    taken_count = 0
    available_count = 0
    temp_fail_count = 0
    last_code = None

    try:
        server = smtplib.SMTP(timeout=SMTP_TIMEOUT)
        server.connect(mx, 25)
        server.ehlo(HELO_DOMAIN)
        
        # 🔥 MAIL FROM फॉलबैक (503 से बचने के लिए)
        code_m = 0
        for mail_from in ["FROM:<>", f"FROM:<postmaster@{domain}>", f"FROM:<verify@{domain}>"]:
            code_m, _ = server.docmd("MAIL", mail_from)
            if code_m == 250:
                break
        
        if code_m != 250:
            server.quit()
            return f"⚠️ <b>MAIL FROM Error ({code_m})</b>"
        
        for i in range(attempts):
            try:
                c1, msg1 = server.docmd("RCPT", f"TO:<{email}>")
            except Exception:
                # कनेक्शन टूटने पर नया कनेक्शन
                server.quit()
                server = smtplib.SMTP(timeout=SMTP_TIMEOUT)
                server.connect(mx, 25)
                server.ehlo(HELO_DOMAIN)
                server.docmd("MAIL", "FROM:<>")
                c1, msg1 = server.docmd("RCPT", f"TO:<{email}>")
            
            last_code = c1
            last_msg = msg1.decode() if isinstance(msg1, bytes) else str(msg1)
            msg_lower = last_msg.lower()
            
            print(f"Attempt {i+1}: RCPT code = {c1}, msg = {last_msg}")
            
            # 🔥 पहले टेक्स्ट देखो
            if any(k in msg_lower for k in ["not found", "not exist", "unknown", "no such", "does not exist"]):
                available_count += 1
            elif any(k in msg_lower for k in ["exist", "ok", "success", "accepted"]):
                taken_count += 1
            # अगर टेक्स्ट में साफ नहीं, तो कोड देखो
            elif c1 == 250:
                taken_count += 1
            elif c1 == 550:
                available_count += 1
            elif c1 in (450, 451, 452):
                temp_fail_count += 1
            else:
                temp_fail_count += 1
            
            time.sleep(0.5)
        
        server.quit()
        
    except Exception as e:
        print(f"SMTP Error: {e}")
        return f"⚠️ <b>SMTP Error</b>"
    
    print(f"Taken: {taken_count}, Available: {available_count}, TempFail: {temp_fail_count}")
    
    if temp_fail_count >= 3:
        return "🟡 <b>Error (Temporary Failure)</b>"
    
    if taken_count >= 3 and taken_count > available_count:
        return "🔴 <b>Taken</b>"
    
    if available_count >= 3 and available_count > taken_count:
        return "🟢 <b>Available</b>"
    
    if taken_count > available_count:
        return "🔴 <b>Taken</b>"
    elif available_count > taken_count:
        return "🟢 <b>Available</b>"
    else:
        return f"❓ <b>Uncertain ({last_code})</b>"

# ==================== TELEGRAM HELPERS ====================
def send_message(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try:
        r = requests.post(f"{API_URL}/sendMessage", data=data, timeout=5).json()
        return r.get("result", {}).get("message_id")
    except Exception: return None

def edit_message(chat_id, message_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "HTML"}
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try:
        r = requests.post(f"{API_URL}/editMessageText", data=data, timeout=5).json()
        if r.get("ok"): return True
    except Exception: pass
    return False

def delete_message(chat_id, message_id):
    try: requests.post(f"{API_URL}/deleteMessage", data={"chat_id": chat_id, "message_id": message_id}, timeout=3)
    except Exception: pass

def send_chat_action(chat_id, action="typing"):
    try: requests.post(f"{API_URL}/sendChatAction", data={"chat_id": chat_id, "action": action}, timeout=3)
    except Exception: pass

def send_dice(chat_id, emoji="🎲"):
    try:
        requests.post(f"{API_URL}/sendDice", data={
            "chat_id": chat_id, "emoji": emoji
        }, timeout=3)
    except Exception: pass

def send_photo(chat_id, photo_url, caption, reply_markup=None):
    data = {"chat_id": chat_id, "photo": photo_url, "caption": caption, "parse_mode": "HTML"}
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try:
        r = requests.post(f"{API_URL}/sendPhoto", data=data, timeout=8).json()
        if r.get("ok"): return r.get("result", {}).get("message_id")
    except Exception: pass
    return None

def forward_message(chat_id, from_chat_id, message_id):
    data = {"chat_id": chat_id, "from_chat_id": from_chat_id, "message_id": message_id}
    try:
        r = requests.post(f"{API_URL}/forwardMessage", data=data, timeout=4).json()
        return r.get("result", {}).get("message_id")
    except Exception: return None

def answer_callback(callback_query_id, text=None):
    data = {"callback_query_id": callback_query_id}
    if text: data["text"] = text
    try: requests.post(f"{API_URL}/answerCallbackQuery", data=data, timeout=3)
    except Exception: pass

def clear_pending_updates():
    try: requests.get(f"{API_URL}/deleteWebhook?drop_pending_updates=True", timeout=5)
    except Exception: pass

def get_updates(offset=None):
    try:
        resp = requests.get(f"{API_URL}/getUpdates", params={"timeout": 3, "offset": offset}, timeout=4)
        return resp.json().get("result", [])
    except Exception: return []

# ==================== PLANS ====================
PLANS = {
    "plan_19":  {"price": 19,  "checks": 500,  "days": 0,  "name": "₹19 ➜ 500 Mail Check"},
    "plan_29":  {"price": 29,  "checks": 1000, "days": 0,  "name": "₹29 ➜ 1000 Mail Check"},
    "plan_49":  {"price": 49,  "checks": 2000, "days": 0,  "name": "₹49 ➜ 2000 Mail Check"},
    "plan_99":  {"price": 99,  "checks": -1,   "days": 10, "name": "₹99 ➜ 10 Days Unlimited"},
    "plan_199": {"price": 199, "checks": -1,   "days": 30, "name": "₹199 ➜ 1 Month Unlimited"}
}

# ==================== QR ====================
def build_upi_link(amount, note="HARRY"):
    params = {"pa": UPI_ID, "pn": UPI_NAME, "am": f"{amount:.2f}", "cu": "INR", "tn": note}
    return "upi://pay?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)

def make_qr_url(amount):
    upi_link = build_upi_link(amount)
    encoded = urllib.parse.quote(upi_link, safe="")
    return [f"https://api.qrserver.com/v1/create-qr-code/?size=500x500&margin=12&data={encoded}&color=000000&bgcolor=FFFFFF&qzone=2"]

def send_payment_qr_photo(chat_id, amount, caption, reply_markup):
    for qr_url in make_qr_url(amount):
        try:
            mid = send_photo(chat_id, qr_url, caption, reply_markup=reply_markup)
            if mid: return mid
        except Exception:
            continue
    send_message(chat_id, caption, reply_markup=reply_markup)
    return None

# ==================== MENUS ====================
def send_welcome(chat_id, user_first_name="User", message_id=None):
    user = get_user(chat_id)
    if user["is_blocked"]:
        send_message(chat_id, "<b>🚫 You are blocked by admin.</b>")
        return

    safe_name = html.escape(str(user_first_name))
    current_plan = "<b>Unlimited Plan 👑</b>" if user["is_unlimited"] else ("<b>Active Credits Plan 💎</b>" if user["credits"] > 0 else "<b>No Active Plan ❌</b>")
    avail_credits = "<b>♾️ UNLIMITED</b>" if user["is_unlimited"] else f"<b>{user['credits']}</b>"

    caption = (
        "<b>~ ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ʜᴀʀʀʏ ʜɪ2 ᴄʜᴇᴄᴋᴇʀ ʙᴏᴛ 😋 ~</b>\n\n"
        f"<b>👤 𝗠𝘆 𝗡𝗮𝗺𝗲: {safe_name}</b>\n"
        f"<b>📜 𝗠𝘆 𝗖𝘂𝗿𝗿𝗲𝗻𝘁 𝗣𝗹𝗮𝗻: {current_plan}</b>\n"
        f"<b>⚡ 𝗠𝘆 𝗔𝘃𝗮𝗶𝗹𝗮𝗯𝗹𝗲 𝗖𝗿𝗲𝗱𝗶𝘁𝘀: {avail_credits}</b>\n\n"
        f"<b>👑 𝗢𝘄𝗻𝗲𝗿: {OWNER_NAME}</b>\n"
        f"<b>🛡️ 𝗦𝘂𝗽𝗽𝗼𝗿𝘁: {ADMIN_HANDLE}</b>\n\n"
        "<b>👉 Select an option below to start:</b>"
    )

    if user["is_unlimited"]:
        buttons = [
            [{"text": "⚡️ 𝐒𝐈𝐍𝐆𝐋𝐄 𝐌𝐎𝐃𝐄", "callback_data": "mode_single"},
             {"text": "🚀 𝐁𝐔𝐋𝐊 𝐌𝐎𝐃𝐄", "callback_data": "mode_bulk"}],
            [{"text": "📊 𝐌𝐘 𝐒𝐓𝐀𝐓𝐔𝐒", "callback_data": "view_status"}]
        ]
    else:
        buttons = [
            [{"text": "⚡️ 𝐒𝐈𝐍𝐆𝐋𝐄 𝐌𝐎𝐃𝐄", "callback_data": "mode_single"},
             {"text": "🚀 𝐁𝐔𝐋𝐊 𝐌𝐎𝐃𝐄", "callback_data": "mode_bulk"}],
            [{"text": "💎 𝐁𝐔𝐘 𝐂𝐑𝐄𝐃𝐈𝐓𝐒", "callback_data": "buy_plans"},
             {"text": "📊 𝐌𝐘 𝐒𝐓𝐀𝐓𝐔𝐒", "callback_data": "view_status"}]
        ]

    if chat_id == ADMIN_ID:
        buttons.append([{"text": "🛡️ 𝐀𝐃𝐌𝐈𝐍 𝐏𝐀𝐍𝐄𝐋", "callback_data": "admin_panel"}])

    keyboard = {"inline_keyboard": buttons}
    if message_id: delete_message(chat_id, message_id)
    sent = send_photo(chat_id, START_IMAGE_URL, caption, reply_markup=keyboard)
    if not sent: send_message(chat_id, caption, reply_markup=keyboard)

def send_status(chat_id, user_first_name="User", message_id=None):
    user = get_user(chat_id)
    safe_name = html.escape(str(user_first_name))
    current_plan = "<b>Unlimited Plan 👑</b>" if user["is_unlimited"] else ("<b>Active Credits Plan 💎</b>" if user["credits"] > 0 else "<b>No Active Plan ❌</b>")
    avail_credits = "<b>♾️ UNLIMITED</b>" if user["is_unlimited"] else f"<b>{user['credits']}</b>"

    msg = (
        "<b>╔═══════════════════════════╗</b>\n<b>║  📊 𝗬𝗢𝗨𝗥 𝗔𝗖𝗖𝗢𝗨𝗡𝗧 𝗦𝗧𝗔𝗧𝗨𝗦 📊  ║</b>\n<b>╚═══════════════════════════╝</b>\n\n"
        f"<b>👤 𝗠𝘆 𝗡𝗮𝗺𝗲: {safe_name}</b>\n<b>🆔 𝗠𝘆 𝗜𝗗: <code>{chat_id}</code></b>\n"
        f"<b>📜 𝗠𝘆 𝗖𝘂𝗿𝗿𝗲𝗻𝘁 𝗣𝗹𝗮𝗻: {current_plan}</b>\n<b>⚡ 𝗠𝘆 𝗔𝘃𝗮𝗶𝗹𝗮𝗯𝗹𝗲 𝗖𝗿𝗲𝗱𝗶𝘁𝘀: {avail_credits}</b>\n"
        f"<b>👑 𝗢𝘄𝗻𝗲𝗿: {OWNER_NAME}</b>"
    )
    buttons = [[{"text": "🔙 𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "callback_data": "back_menu"}]]
    if not user["is_unlimited"]:
        buttons.insert(0, [{"text": "💎 𝐁𝐔𝐘 𝐂𝐑𝐄𝐃𝐈𝐓𝐒", "callback_data": "buy_plans"}])
    keyboard = {"inline_keyboard": buttons}
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup=keyboard)

def send_plans(chat_id, message_id=None):
    user = get_user(chat_id)
    if user["is_unlimited"]:
        msg = "<b>👑 YOU ALREADY HAVE UNLIMITED ACCESS!</b>"
        keyboard = {"inline_keyboard": [[{"text": "🔙 𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "callback_data": "back_menu"}]]}
        if message_id: delete_message(chat_id, message_id)
        send_message(chat_id, msg, reply_markup=keyboard)
        return

    msg = (
        "<b>╔═══════════════════════════╗</b>\n<b>║   💎 𝗦𝗨𝗕𝗦𝗖𝗥𝗜𝗣𝗧𝗜𝗢𝗡 𝗣𝗟𝗔𝗡𝗦 💎   ║</b>\n<b>╚═══════════════════════════╝</b>\n\n"
        "<b>✨ Choose a plan below to add credits instantly!</b>\n\n"
        "<b>🔥 ₹19 ➜ 500 Mail Checks</b>\n"
        "<b>🔹 ₹29 ➜ 1,000 Mail Checks</b>\n"
        "<b>🔹 ₹49 ➜ 2,000 Mail Checks</b>\n"
        "<b>👑 ₹99 ➜ 10 Days Unlimited</b>\n"
        "<b>👑 ₹199 ➜ 1 Month Unlimited</b>\n\n"
        f"<b>👑 𝗢𝘄𝗻𝗲𝗿: {OWNER_NAME}</b>\n\n<b>👉 Click any button below to proceed:</b>"
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "🔥 ₹19 ➜ 500 Mails", "callback_data": "buy_plan_plan_19"}],
            [{"text": "💰 ₹29 ➜ 1000 Mails", "callback_data": "buy_plan_plan_29"}],
            [{"text": "💰 ₹49 ➜ 2000 Mails", "callback_data": "buy_plan_plan_49"}],
            [{"text": "⏳ ₹99 ➜ 10 Days Unlimited", "callback_data": "buy_plan_plan_99"}],
            [{"text": "👑 ₹199 ➜ 1 Month Unlimited", "callback_data": "buy_plan_plan_199"}],
            [{"text": "🔙 𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "callback_data": "back_menu"}]
        ]
    }
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup=keyboard)

def send_payment_qr(chat_id, plan_key, message_id=None):
    user = get_user(chat_id)
    if user["is_unlimited"]:
        send_plans(chat_id, message_id=message_id)
        return
    if plan_key not in PLANS:
        send_message(chat_id, "<b>❌ Invalid Plan</b>")
        return
    plan = PLANS[plan_key]
    price = plan["price"]
    caption = (
        f"<b>╔═══════════════════════════╗</b>\n<b>║   💳 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗜𝗡𝗦𝗧𝗥𝗨𝗖𝗧𝗜𝗢𝗡𝗦 💳 ║</b>\n<b>╚═══════════════════════════╝</b>\n\n"
        f"<b>📌 SELECTED PLAN: {plan['name']}</b>\n"
        f"<b>💰 AMOUNT TO PAY: ₹{price}</b>\n"
        f"<b>🆔 UPI ID: <code>{UPI_ID}</code></b>\n\n"
        "<b>⚡ INSTRUCTIONS:</b>\n"
        "<b>1. Scan the QR code above using any UPI App.</b>\n"
        f"<b>2. Complete the payment of ₹{price}.</b>\n"
        "<b>3. Click 'I HAVE PAID ✅' below and send screenshot.</b>\n\n"
        f"<b>👑 𝗢𝘄𝗻𝗲𝗿: {OWNER_NAME}</b>"
    )
    keyboard = {"inline_keyboard": [
        [{"text": "I HAVE PAID ✅", "callback_data": f"paid_{plan_key}"}],
        [{"text": "❌ CANCEL", "callback_data": "back_menu"}]
    ]}
    if message_id: delete_message(chat_id, message_id)
    send_payment_qr_photo(chat_id, price, caption, keyboard)

# ==================== ADMIN PANEL ====================
def send_admin_panel(chat_id, message_id=None):
    msg = "<b>🛡️ 𝐀𝐃𝐌𝐈𝐍 𝐏𝐀𝐍𝐄𝐋</b>\n\nअपना काम चुनें:"
    keyboard = {"inline_keyboard": [
        [{"text": "➕ Add Credits", "callback_data": "admin_add_credits"}],
        [{"text": "➖ Remove Credits", "callback_data": "admin_remove_credits"}],
        [{"text": "♾️ Give Unlimited", "callback_data": "admin_unlimited"}],
        [{"text": "🚫 Block User", "callback_data": "admin_block"}],
        [{"text": "✅ Unblock User", "callback_data": "admin_unblock"}],
        [{"text": "📢 Broadcast", "callback_data": "admin_broadcast"}],
        [{"text": "🔙 𝐌𝐀𝐈𝐍 𝐌𝐄𝐍𝐔", "callback_data": "back_menu"}]
    ]}
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup=keyboard)

# ==================== PROCESSING ====================
def process_single_check(chat_id, username):
    user = get_user(chat_id)
    if not user["is_unlimited"] and user["credits"] < 1:
        send_plans(chat_id)
        return

    proc_msg_id = send_message(chat_id, "<b>⏳ 𝐘𝐨𝐮𝐫 𝐌𝐚𝐢𝐥 𝐂𝐡𝐞𝐜𝐤𝐢𝐧𝐠... 𝐏𝐥𝐞𝐚𝐬𝐞 𝐖𝐚𝐢𝐭 🚀</b>")
    send_chat_action(chat_id, "typing")
    threading.Thread(target=lambda: [send_chat_action(chat_id, "typing") or time.sleep(1.5) for _ in range(3)], daemon=True).start()

    username = username.strip().lower()
    if "@" in username:
        emails_to_check = [username]
    else:
        emails_to_check = [f"{username}@hi2.in", f"{username}@telegmail.com"]

    if not deduct_user_credits(chat_id, len(emails_to_check)):
        edit_message(chat_id, proc_msg_id, "<b>❌ INSUFFICIENT CREDITS! BUY A PLAN.</b>")
        send_plans(chat_id)
        return

    def worker(email):
        return f"<b>• 📧 <code>{email}</code> ➜ {get_hi2_status(email)}</b>"

    with ThreadPoolExecutor(max_workers=2) as sub_exec:
        results = list(sub_exec.map(worker, emails_to_check))

    final_msg = "\n".join(results)
    send_dice(chat_id, random.choice(["🎲", "🎯", "🏀", "⚽", "🎰"]))
    time.sleep(1.2)
    if proc_msg_id: edit_message(chat_id, proc_msg_id, final_msg)
    else: send_message(chat_id, final_msg)

def process_bulk_check(chat_id, text):
    raw_emails = text.strip().split()
    emails = [e.strip().lower() for e in raw_emails if e.strip() and "@" in e]
    if not emails:
        send_message(chat_id, "<b>❌ NO VALID EMAILS PROVIDED.</b>")
        return

    user = get_user(chat_id)
    if not user["is_unlimited"] and user["credits"] < len(emails):
        send_message(chat_id, f"<b>❌ INSUFFICIENT CREDITS! YOU HAVE {user['credits']} CREDITS LEFT BUT SENT {len(emails)} EMAILS.</b>")
        send_plans(chat_id)
        return

    proc_msg_id = send_message(chat_id, f"<b>⏳ 𝐂𝐡𝐞𝐜𝐤𝐢𝐧𝐠 {len(emails)} 𝐄𝐦𝐚𝐢𝐥𝐬... 𝐏𝐥𝐞𝐚𝐬𝐞 𝐖𝐚𝐢𝐭 🚀</b>")
    send_chat_action(chat_id, "typing")
    threading.Thread(target=lambda: [send_chat_action(chat_id, "typing") or time.sleep(1.5) for _ in range(3)], daemon=True).start()

    if not deduct_user_credits(chat_id, len(emails)):
        edit_message(chat_id, proc_msg_id, "<b>❌ ERROR DEDUCTING CREDITS!</b>")
        return

    results_dict = {}
    def worker(email):
        return email, get_hi2_status(email)

    with ThreadPoolExecutor(max_workers=5) as sub_exec:
        futures = [sub_exec.submit(worker, email) for email in emails]
        for future in as_completed(futures):
            email, status_str = future.result()
            results_dict[email] = status_str

    results = [f"<b>• 📧 <code>{email}</code> ➜ {results_dict[email]}</b>" for email in emails if email in results_dict]
    final_msg = "\n".join(results)

    send_dice(chat_id, "🎲")
    time.sleep(1.2)
    if proc_msg_id: edit_message(chat_id, proc_msg_id, final_msg)
    else: send_message(chat_id, final_msg)

# ==================== DISPATCHER ====================
def handle_single_update(update, user_modes):
    if "callback_query" in update:
        cq = update["callback_query"]
        cq_id = cq["id"]
        answer_callback(cq_id)

        chat_id = cq.get("message", {}).get("chat", {}).get("id")
        msg_id = cq.get("message", {}).get("message_id")
        if not chat_id: return

        data = cq.get("data", "")
        from_user = cq.get("from", {})
        first_name = from_user.get("first_name", "User")

        if data == "admin_panel":
            if chat_id == ADMIN_ID:
                send_admin_panel(chat_id, message_id=msg_id)
            return

        if data == "admin_add_credits":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_user_add_credits")
                send_message(chat_id, "<b>उस User की ID भेजें जिसे क्रेडिट जोड़ना है:</b>")
            return

        if data == "admin_remove_credits":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_user_remove_credits")
                send_message(chat_id, "<b>उस User की ID भेजें जिसके क्रेडिट घटाने हैं:</b>")
            return

        if data == "admin_unlimited":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_user_unlimited")
                send_message(chat_id, "<b>उस User की ID भेजें जिसे Unlimited देना है:</b>")
            return

        if data == "admin_block":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_user_block")
                send_message(chat_id, "<b>उस User की ID भेजें जिसे ब्लॉक करना है:</b>")
            return

        if data == "admin_unblock":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_user_unblock")
                send_message(chat_id, "<b>उस User की ID भेजें जिसे अनब्लॉक करना है:</b>")
            return

        if data == "admin_broadcast":
            if chat_id == ADMIN_ID:
                update_user_state(chat_id, "admin_wait_broadcast")
                send_message(chat_id, "<b>ब्रॉडकास्ट मैसेज भेजें:</b>")
            return

        if data == "buy_plans": send_plans(chat_id, message_id=msg_id)
        elif data == "view_status": send_status(chat_id, user_first_name=first_name, message_id=msg_id)
        elif data.startswith("buy_plan_"):
            plan_key = data.replace("buy_plan_", "")
            send_payment_qr(chat_id, plan_key, message_id=msg_id)
        elif data.startswith("paid_"):
            plan_key = data.replace("paid_", "")
            update_user_state(chat_id, f"awaiting_proof_{plan_key}")
            delete_message(chat_id, msg_id)
            send_message(chat_id, "<b>𝗦𝗘𝗡𝗗 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗦𝗖𝗥𝗘𝗘𝗡𝗦𝗛𝗢𝗧 👇🏻😽💗</b>")
        elif data.startswith("approve_"):
            parts = data.split("_", 2)
            target_user_id = int(parts[1])
            plan_key = parts[2]
            if plan_key in PLANS:
                plan = PLANS[plan_key]
                add_user_credits(target_user_id, plan["checks"], plan.get("days", 0))
                checks_text = "UNLIMITED" if plan["checks"] == -1 else f"{plan['checks']} Mail Check"
                send_message(target_user_id, f"<b>🎉 PAYMENT APPROVED!\n\nPLAN ACTIVATED: {plan['name']}\nCREDITS ADDED: {checks_text}\n\n👑 𝗢𝘄𝗻𝗲𝗿: {OWNER_NAME}</b>")
                edit_message(ADMIN_ID, msg_id, f"<b>✅ APPROVED USER <code>{target_user_id}</code> FOR {plan['name']}</b>")
        elif data.startswith("reject_"):
            target_user_id = int(data.split("_", 1)[1])
            send_message(target_user_id, "<b>❌ PAYMENT REJECTED BY ADMIN! CONTACT SUPPORT IF THIS IS A MISTAKE.</b>")
            edit_message(ADMIN_ID, msg_id, f"<b>❌ REJECTED USER <code>{target_user_id}</code></b>")
        elif data == "mode_single":
            user = get_user(chat_id)
            if not user["is_unlimited"] and user["credits"] < 1: send_plans(chat_id, message_id=msg_id)
            else:
                user_modes[chat_id] = "single"
                delete_message(chat_id, msg_id)
                send_message(chat_id, "<b>𝗦𝗲𝗻𝗱 𝗺𝗮𝗶𝗹 📩👇🏻</b>")
        elif data == "mode_bulk":
            user = get_user(chat_id)
            if not user["is_unlimited"] and user["credits"] < 1: send_plans(chat_id, message_id=msg_id)
            else:
                user_modes[chat_id] = "bulk"
                delete_message(chat_id, msg_id)
                send_message(chat_id, "<b>𝗦𝗲𝗻𝗱 𝗺𝗮𝗶𝗹 𝗹𝗶𝗻𝗲 𝗯𝘆 𝗹𝗶𝗻𝗲 📩📍👇🏻</b>")
        elif data == "back_menu":
            user_modes[chat_id] = None
            send_welcome(chat_id, user_first_name=first_name, message_id=msg_id)

    elif "message" in update:
        msg = update["message"]
        chat_id = msg["chat"]["id"]
        user = get_user(chat_id)
        text = msg.get("text", "")
        from_user = msg.get("from", {})
        first_name = from_user.get("first_name", "User")

        if user["is_blocked"]:
            send_message(chat_id, "<b>🚫 You are blocked by admin.</b>")
            return

        if chat_id == ADMIN_ID and user["state"].startswith("admin_"):
            state = user["state"]
            if state == "admin_wait_user_add_credits":
                try:
                    uid, amt = text.split()
                    add_user_credits(int(uid), int(amt))
                    send_message(chat_id, f"<b>✅ Added {amt} credits to {uid}</b>")
                except:
                    send_message(chat_id, "<b>❌ Format: UserID Amount</b>")
                update_user_state(chat_id, "")
                return
            elif state == "admin_wait_user_remove_credits":
                try:
                    uid, amt = text.split()
                    add_user_credits(int(uid), -int(amt))
                    send_message(chat_id, f"<b>✅ Removed {amt} credits from {uid}</b>")
                except:
                    send_message(chat_id, "<b>❌ Format: UserID Amount</b>")
                update_user_state(chat_id, "")
                return
            elif state == "admin_wait_user_unlimited":
                try:
                    uid, days = text.split()
                    add_user_credits(int(uid), -1, int(days))
                    send_message(chat_id, f"<b>✅ Unlimited {days} days to {uid}</b>")
                except:
                    send_message(chat_id, "<b>❌ Format: UserID Days (0 = lifetime)</b>")
                update_user_state(chat_id, "")
                return
            elif state == "admin_wait_user_block":
                try:
                    uid = int(text.strip())
                    set_user_blocked(uid, True)
                    send_message(chat_id, f"<b>✅ Blocked {uid}</b>")
                except:
                    send_message(chat_id, "<b>❌ Format: UserID</b>")
                update_user_state(chat_id, "")
                return
            elif state == "admin_wait_user_unblock":
                try:
                    uid = int(text.strip())
                    set_user_blocked(uid, False)
                    send_message(chat_id, f"<b>✅ Unblocked {uid}</b>")
                except:
                    send_message(chat_id, "<b>❌ Format: UserID</b>")
                update_user_state(chat_id, "")
                return
            elif state == "admin_wait_broadcast":
                users = get_all_users()
                count = 0
                for u in users:
                    if send_message(u, f"<b>📢 ADMIN BROADCAST</b>\n\n{text}"): count += 1
                    time.sleep(0.05)
                send_message(chat_id, f"<b>✅ Broadcast sent to {count} users!</b>")
                update_user_state(chat_id, "")
                return

        if user["state"].startswith("awaiting_proof_"):
            plan_key = user["state"].replace("awaiting_proof_", "")
            if "photo" in msg:
                update_user_state(chat_id, "")
                send_message(chat_id, "<b>𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗩𝗘𝗥𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡 𝗣𝗘𝗡𝗗𝗜𝗡𝗚 𝗪𝗔𝗜𝗧 𝗙𝗢𝗥 𝗔𝗗𝗠𝗜𝗡 𝗔𝗣𝗣𝗥𝗢𝗩𝗔𝗟 ✅🌷!!</b>")
                forward_message(ADMIN_ID, chat_id, msg["message_id"])
                safe_name = html.escape(first_name)
                username_val = f"@{from_user.get('username')}" if from_user.get("username") else "N/A"
                admin_msg = f"<b>🚨 NEW PAYMENT REQUEST</b>\n\n<b>• User: {safe_name}</b>\n<b>• Username: {username_val}</b>\n<b>• User ID: <code>{chat_id}</code></b>\n<b>• Plan: {PLANS[plan_key]['name']}</b>\n<b>• Price: ₹{PLANS[plan_key]['price']}</b>"
                keyboard = {"inline_keyboard": [[{"text": "Approve ✅", "callback_data": f"approve_{chat_id}_{plan_key}"}, {"text": "Reject ❌", "callback_data": f"reject_{chat_id}"}]]}
                send_message(ADMIN_ID, admin_msg, reply_markup=keyboard)
            else:
                send_message(chat_id, "<b>⚠️ PLEASE SEND A PHOTO SCREENSHOT OF YOUR PAYMENT.</b>")
        elif text == "/start" or text == "/help":
            user_modes[chat_id] = None
            send_welcome(chat_id, user_first_name=first_name)
        elif text.startswith("/broadcast"):
            if chat_id == ADMIN_ID:
                bcast_msg = text.replace("/broadcast", "").strip()
                if not bcast_msg: send_message(chat_id, "<b>Usage: /broadcast Your message here</b>")
                else:
                    users = get_all_users()
                    count = 0
                    for u in users:
                        if send_message(u, f"<b>📢 ADMIN BROADCAST</b>\n\n{bcast_msg}"): count += 1
                        time.sleep(0.05)
                    send_message(chat_id, f"<b>✅ Broadcast sent to {count} users!</b>")
            else:
                send_message(chat_id, "<b>🚫 You are not authorized to use this command.</b>")
        elif text and not text.startswith("/"):
            current_mode = user_modes.get(chat_id)
            if current_mode is None: send_welcome(chat_id, user_first_name=first_name)
            elif current_mode == "single": executor.submit(process_single_check, chat_id, text)
            elif current_mode == "bulk": executor.submit(process_bulk_check, chat_id, text)

# ==================== RUNNER ====================
def run_bot():
    clear_pending_updates()
    print(f"{fg_green}╔═══━━━───〔 ✦ 〕───━━━═══╗\n║  𝗛𝗔𝗥𝗥𝗬 𝗠𝗔𝗜𝗟 𝗕𝗢𝗧 (FINAL) ║\n╚═══━━━───〔 ✦ 〕───━━━═══╝{reset}")
    last_update_id = 0
    user_modes = {}

    while True:
        try:
            updates = get_updates(offset=last_update_id + 1)
            for update in updates:
                update_id = update.get("update_id")
                if not update_id or update_id in processed_updates: continue
                processed_updates.add(update_id)
                if len(processed_updates) > 5000: processed_updates.clear()
                if update_id >= last_update_id: last_update_id = update_id
                executor.submit(handle_single_update, update, user_modes)
            time.sleep(0.01)
        except KeyboardInterrupt:
            print(f"\n{fg_red}{bold}[!] Bot shutting down...{reset}")
            break
        except Exception as e:
            print(f"{fg_red}{bold}[!] Exception caught: {e}{reset}")
            time.sleep(1)

if __name__ == "__main__":
    if os.name == 'nt': os.system('cls')
    else: os.system('clear')
    run_bot()
