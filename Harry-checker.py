# language: Python, file: Harry-checker.py
import os
import sys
import json
import time
import html
import random
import re
import urllib.parse
import sqlite3
import requests
import subprocess
import threading
import smtplib
import dns.resolver
import shutil
import base64
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==================== AUTO INSTALL ====================
for pkg, mod in [("Pillow", "PIL"), ("qrcode", "qrcode"), ("colorama", "colorama"), ("dnspython", "dns"), ("requests", "requests")]:
    try:
        __import__(mod)
    except ImportError:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
        except Exception as e:
            print(f"Auto-install failed for {pkg}: {e}")

import qrcode
from PIL import Image
try:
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
# मेन बॉट टोकन
BOT_TOKEN = "9118272879:AAE3n260mNuYmYwu30zmM0_2nOCCCcdZXcw"
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# डेटाबेस भेजने वाला बॉट (हर 1 घंटे में DB फाइल यहाँ भेजी जाएगी)
DB_BOT_TOKEN = "9259416330:AAHNprqeloiL8p9FR7OnNaA-FXzYmqpfj3A"
DB_API_URL = f"https://api.telegram.org/bot{DB_BOT_TOKEN}"

ADMIN_ID = 8867173022
OWNER_NAME = "HARRY"
ADMIN_HANDLE = "@Haxxy9i"

UPI_ID = "paytmqr2810050501011qr9l6n8gekb@paytm"
UPI_NAME = "HARSHU"
UPI_QR_URL = "https://kommodo.ai/i/Rrz5hX20DwcI6fzcIlFH"

USDT_ADDRESS = "TEB1asVaGzv7fxRXkBJPn8bw5xmseHCxh8"
USDT_QR_URL = "https://kommodo.ai/i/ak8JavMQYY7A1akufXwd"
USDT_RATE = 90

START_IMAGE_URL = "https://kommodo.ai/i/mQBcZycchc7fToIBYJqr"

# लोकल डेटाबेस फाइल
DB_FILE = "harry_bot_database.db"

# ==================== PREMIUM EMOJIS ====================
EMOJI_IDS = {
    "heart": "5258213299534704567", "black_heart": "6071331603160768211", "check": "5258057740114210784",
    "blue_check": "6253747969552554309", "tricolor": "6053229067627403435", "purple_pay": "6339189682412197418",
    "gpay": "6338934127563117814", "usdt_teal": "5319015704140199892", "crown": "6314209323689974178",
    "diamond": "6316832887282866864", "star": "6338934127563117814", "lightning": "6339189682412197418",
    "lightning2": "6316768084816304123", "gun": "6253672992308469333", "explosion": "4990525038995178221",
    "fire": "5033135113186050948", "sickle": "6145465006432459177", "money_face": "5188605164000395914",
    "money_cool": "5294147877856104372", "money_wings": "5472239203590888751", "money_bag": "4965219701572503640",
    "money_gun": "6080131965380464129", "gift": "5282884291762610161", "inbox": "5472239203590888751",
    "email": "5008025248314950702", "email_box": "5472239203590888751", "spiderman": "5032957838410908516",
    "mask_red": "4992321761254048586", "mask_miles": "5033135113186050948", "mask_gwen": "5032895707414004576",
    "fairy": "6147471748297136627", "relax": "6064248102578032669", "rocket": "5188481279963715781",
    "shield": "5258221344663148435", "medal": "5258096772776994687", "bell": "5258135214357098061",
    "book": "5258204541876492118", "bulb": "5258236804606861093", "gear": "5258213299534704567",
    "warning": "5258057740114210784", "search": "5258096772776994687", "chart": "5258135214357098061",
    "18plus": "4956618024539915008", "red_mask2": "4992321761254048586"
}

def em(name):
    eid = EMOJI_IDS.get(name)
    if not eid: return ""
    emoji_map = {
        "heart": "🤍", "black_heart": "🖤", "check": "✅", "blue_check": "☑️",
        "tricolor": "💳", "purple_pay": "पे", "gpay": "🌟", "usdt_teal": "💲",
        "crown": "👑", "diamond": "💎", "star": "🌟",
        "lightning": "⚡", "lightning2": "⚡", "gun": "🔫", "explosion": "💥", "fire": "🔥", "sickle": "🌙",
        "money_face": "🤑", "money_cool": "😎", "money_wings": "💸", "money_bag": "💰", "money_gun": "🔫",
        "gift": "🎁", "inbox": "📩",
        "email": "📧", "email_box": "✉️", "spiderman": "🕷️",
        "mask_red": "🎭", "mask_miles": "🕷️", "mask_gwen": "🕸️",
        "fairy": "🧚", "relax": "😌", "rocket": "🚀",
        "shield": "🛡️", "medal": "🏅", "bell": "🔔", "book": "📖", "bulb": "💡",
        "gear": "⚙️", "warning": "⚠️", "search": "🔍", "chart": "📊",
        "18plus": "🔞", "red_mask2": "🎭"
    }
    return f'<tg-emoji emoji-id="{eid}">{emoji_map.get(name, "")}</tg-emoji>'

def avail_emoji(): return "🟢"
def taken_emoji(): return "🔴"
def err_emoji(): return "🟡"

dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
dns.resolver.default_resolver.nameservers = ['8.8.8.8', '1.1.1.1']

SMTP_TIMEOUT = 15
HELO_DOMAIN = "example.com"
BULK_LIMIT = 500

executor = ThreadPoolExecutor(max_workers=50)
processed_updates = set()
last_results = {}
pending_bulk = {}
bulk_sessions = {}
bulk_session_counter = 0
bulk_session_lock = threading.Lock()
pending_plan_choice = {}

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-type", "text/plain"); self.end_headers(); self.wfile.write(b"OK")
    def log_message(self, format, *args): pass

def start_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    try: HTTPServer(("0.0.0.0", port), HealthCheckHandler).serve_forever()
    except Exception: pass

threading.Thread(target=start_dummy_server, daemon=True).start()

# ==================== DATABASE SYNC TO DB BOT (Har 1 Ghante) ====================
def send_db_file_to_db_bot():
    try:
        if not os.path.exists(DB_FILE):
            return
        with open(DB_FILE, "rb") as f:
            files = {"document": (DB_FILE, f, "application/octet-stream")}
            data = {
                "chat_id": ADMIN_ID,
                "caption": f"📦 <b>DATABASE UPDATED</b>\n⏰ <b>Time:</b> {time.strftime('%Y-%m-%d %H:%M:%S')}",
                "parse_mode": "HTML",
            }
            r = requests.post(f"{DB_API_URL}/sendDocument", data=data, files=files, timeout=30)
            if r.status_code == 200:
                print("[DB] Database file sent to DB bot successfully")
            else:
                print(f"[DB] DB bot send failed: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"[DB] Send error: {e}")

def db_sync_worker():
    time.sleep(60)
    while True:
        send_db_file_to_db_bot()
        time.sleep(3600)

threading.Thread(target=db_sync_worker, daemon=True).start()

# ==================== DATABASE (LOCAL) ====================
def get_setting(key, default=""):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key = ?", (key,)); row = c.fetchone(); conn.close()
    return row[0] if row else default

def set_setting(key, value):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit(); conn.close()

def init_db():
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY, credits INTEGER DEFAULT 0, is_unlimited INTEGER DEFAULT 0,
                    unlimited_until INTEGER DEFAULT 0, state TEXT DEFAULT '', is_blocked INTEGER DEFAULT 0,
                    is_admin INTEGER DEFAULT 0, mail_checks INTEGER DEFAULT 0, join_time INTEGER DEFAULT 0
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS coupons (
                    code TEXT PRIMARY KEY, credits INTEGER DEFAULT 0,
                    max_uses INTEGER DEFAULT 1, used_count INTEGER DEFAULT 0
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT DEFAULT '')''')
    conn.commit(); conn.close()
    set_setting("welcome_bonus", "50")
    set_setting("referral_bonus", "20")
    set_setting("admin_list", f"{ADMIN_ID}")

init_db()

def get_admins():
    admins = get_setting("admin_list", f"{ADMIN_ID}")
    try: return [int(x.strip()) for x in admins.split(",") if x.strip()]
    except: return [ADMIN_ID]

def add_admin(uid):
    admins = get_admins()
    if uid not in admins: admins.append(uid); set_setting("admin_list", ",".join(map(str, admins)))

def remove_admin(uid):
    if uid == ADMIN_ID: return False
    admins = get_admins()
    if uid in admins: admins.remove(uid); set_setting("admin_list", ",".join(map(str, admins))); return True
    return False

def is_admin(uid): return uid in get_admins()

def get_user(user_id):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT credits, is_unlimited, state, unlimited_until, is_blocked, is_admin, mail_checks, join_time FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, credits, is_unlimited, state, unlimited_until, is_blocked, is_admin, mail_checks, join_time) VALUES (?, 0, 0, '', 0, 0, 0, 0, ?)", (user_id, int(time.time())))
        conn.commit(); user_data = (0, 0, '', 0, 0, 0, 0, 0)
    else: user_data = row
    conn.close()
    if user_data[1] == 1 and user_data[3] > 0 and time.time() > user_data[3]:
        conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
        c.execute("UPDATE users SET is_unlimited = 0, unlimited_until = 0 WHERE user_id = ?", (user_id,))
        conn.commit(); conn.close()
        user_data = (user_data[0], 0, user_data[2], 0, user_data[4], user_data[5], user_data[6], user_data[7])
    return {"credits": user_data[0] or 0, "is_unlimited": bool(user_data[1]), "state": user_data[2] or '', "unlimited_until": user_data[3], "is_blocked": bool(user_data[4]), "is_admin": bool(user_data[5]), "mail_checks": user_data[6] or 0, "join_time": user_data[7] or 0}

def update_user_state(user_id, state):
    get_user(user_id); conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("UPDATE users SET state = ? WHERE user_id = ?", (state, user_id)); conn.commit(); conn.close()

def set_user_blocked(user_id, blocked):
    get_user(user_id); conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("UPDATE users SET is_blocked = ? WHERE user_id = ?", (1 if blocked else 0, user_id)); conn.commit(); conn.close()

def add_user_credits(user_id, amount, days=0):
    get_user(user_id); conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    if amount == -1:
        if days > 0: c.execute("UPDATE users SET is_unlimited = 1, unlimited_until = ? WHERE user_id = ?", (int(time.time()) + days*86400, user_id))
        else: c.execute("UPDATE users SET is_unlimited = 1, unlimited_until = 0 WHERE user_id = ?", (user_id,))
    else: c.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (amount, user_id))
    conn.commit(); conn.close()

def deduct_user_credits(user_id, count):
    user = get_user(user_id)
    if user["is_unlimited"]: return True
    if user["credits"] >= count:
        conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
        c.execute("UPDATE users SET credits = credits - ? WHERE user_id = ?", (count, user_id)); conn.commit(); conn.close(); return True
    return False

def add_mail_checks(user_id, count):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("UPDATE users SET mail_checks = mail_checks + ? WHERE user_id = ?", (count, user_id)); conn.commit(); conn.close()

def get_all_users():
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE is_blocked = 0"); rows = c.fetchall(); conn.close(); return [row[0] for row in rows]

def get_total_users():
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users"); n = c.fetchone()[0]; conn.close(); return n

def get_total_mail_checks():
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT SUM(mail_checks) FROM users"); n = c.fetchone()[0]; conn.close(); return n or 0

def get_user_credits_list():
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT user_id, credits, is_unlimited, mail_checks FROM users ORDER BY credits DESC"); rows = c.fetchall(); conn.close(); return rows

def create_coupon(code, credits, max_uses):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO coupons (code, credits, max_uses, used_count) VALUES (?, ?, ?, 0)", (code, credits, max_uses)); conn.commit(); conn.close()

def redeem_coupon(code, user_id):
    conn = sqlite3.connect(DB_FILE, timeout=10); c = conn.cursor()
    c.execute("SELECT credits, max_uses, used_count FROM coupons WHERE code = ?", (code,)); row = c.fetchone()
    if not row: conn.close(); return "❌ Invalid coupon code."
    credits, max_uses, used_count = row
    if used_count >= max_uses: conn.close(); return "❌ Coupon usage limit reached."
    c.execute("UPDATE coupons SET used_count = used_count + 1 WHERE code = ?", (code,)); conn.commit(); conn.close()
    add_user_credits(user_id, credits)
    return f"✅ Coupon redeemed! You got {credits} credits."

# ==================== SMTP CHECKER ====================
def get_mx(domain):
    try:
        answers = dns.resolver.resolve(domain, 'MX'); mx_records = sorted(answers, key=lambda r: r.preference)
        return [str(r.exchange).rstrip('.') for r in mx_records]
    except Exception: return []

def get_hi2_status(email):
    if "@" not in email: return ("invalid", f"{err_emoji()} <b>Invalid Email</b>")
    local, domain = email.rsplit("@", 1)
    mx_list = get_mx(domain)
    if not mx_list: return ("invalid", f"{err_emoji()} <b>No MX Record</b>")
    mx = mx_list[0]; attempts = 5; taken_count = 0; available_count = 0; temp_fail_count = 0; last_code = None
    try:
        server = smtplib.SMTP(timeout=SMTP_TIMEOUT); server.connect(mx, 25); server.ehlo(HELO_DOMAIN)
        code_m = 0
        for mail_from in ["FROM:<>", f"FROM:<postmaster@{domain}>", f"FROM:<verify@{domain}>"]:
            code_m, _ = server.docmd("MAIL", mail_from)
            if code_m == 250: break
        if code_m != 250: server.quit(); return ("error", f"{err_emoji()} <b>MAIL FROM Error ({code_m})</b>")
        for i in range(attempts):
            try: c1, msg1 = server.docmd("RCPT", f"TO:<{email}>")
            except Exception:
                server.quit(); server = smtplib.SMTP(timeout=SMTP_TIMEOUT); server.connect(mx, 25); server.ehlo(HELO_DOMAIN)
                server.docmd("MAIL", "FROM:<>"); c1, msg1 = server.docmd("RCPT", f"TO:<{email}>")
            last_code = c1; last_msg = msg1.decode() if isinstance(msg1, bytes) else str(msg1); msg_lower = last_msg.lower()
            if "550 free:" in msg_lower or "does not exist" in msg_lower:
                available_count += 1
            elif "550 exists:" in msg_lower or "blocked by the fakemail user" in msg_lower:
                taken_count += 1
            elif any(k in msg_lower for k in ["not found", "not exist", "unknown", "no such"]):
                available_count += 1
            elif any(k in msg_lower for k in ["exist", "ok", "success", "accepted"]):
                taken_count += 1
            elif c1 == 250:
                taken_count += 1
            elif c1 == 550:
                if "free" in msg_lower: available_count += 1
                elif "exists" in msg_lower: taken_count += 1
                else: temp_fail_count += 1
            elif c1 in (450, 451, 452):
                temp_fail_count += 1
            else:
                temp_fail_count += 1
            time.sleep(0.5)
        server.quit()
    except Exception as e:
        print(f"SMTP Error: {e}"); return ("error", f"{err_emoji()} <b>SMTP Error</b>")
    if temp_fail_count >= 3: return ("error", f"{err_emoji()} <b>Error (Temporary Failure)</b>")
    if taken_count >= 3 and taken_count > available_count: return ("taken", f"{taken_emoji()} <b>Taken</b>")
    if available_count >= 3 and available_count > taken_count: return ("available", f"{avail_emoji()} <b>Available</b>")
    if taken_count > available_count: return ("taken", f"{taken_emoji()} <b>Taken</b>")
    elif available_count > taken_count: return ("available", f"{avail_emoji()} <b>Available</b>")
    else: return ("error", f"❓ <b>Uncertain ({last_code})</b>")

# ==================== TELEGRAM API ====================
def sanitize_caption(text):
    clean = re.sub(r'<[^>]+>', '', text)
    clean = html.unescape(clean)
    return clean

def send_message(chat_id, text, reply_markup=None, timeout=15):
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try: return requests.post(f"{API_URL}/sendMessage", data=data, timeout=timeout).json().get("result", {}).get("message_id")
    except: return None

def edit_message(chat_id, message_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "HTML"}
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try: return requests.post(f"{API_URL}/editMessageText", data=data, timeout=10).json().get("ok", False)
    except: return False

def delete_message(chat_id, message_id):
    try: requests.post(f"{API_URL}/deleteMessage", data={"chat_id": chat_id, "message_id": message_id}, timeout=3)
    except: pass

def send_chat_action(chat_id, action="typing"):
    try: requests.post(f"{API_URL}/sendChatAction", data={"chat_id": chat_id, "action": action}, timeout=3)
    except: pass

def send_photo(chat_id, photo_url, caption, reply_markup=None, parse_mode="HTML"):
    data = {"chat_id": chat_id, "photo": photo_url, "caption": caption}
    if parse_mode: data["parse_mode"] = parse_mode
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try: return requests.post(f"{API_URL}/sendPhoto", data=data, timeout=15).json().get("result", {}).get("message_id")
    except: return None

def send_photo_file(chat_id, file_path, caption, reply_markup=None, parse_mode="HTML"):
    data = {"chat_id": chat_id, "caption": caption}
    if parse_mode: data["parse_mode"] = parse_mode
    if reply_markup: data["reply_markup"] = json.dumps(reply_markup)
    try:
        with open(file_path, "rb") as f:
            files = {"photo": f}
            r = requests.post(f"{API_URL}/sendPhoto", data=data, files=files, timeout=25).json()
            if r.get("ok"): return r.get("result", {}).get("message_id")
            else: print(f"Photo file API error: {r}")
    except Exception as e:
        print(f"Photo file error: {e}")
    return None

def forward_message(chat_id, from_chat_id, message_id):
    try:
        r = requests.post(f"{API_URL}/forwardMessage", data={"chat_id": chat_id, "from_chat_id": from_chat_id, "message_id": message_id}, timeout=15).json()
        if r.get("ok"): return r.get("result", {}).get("message_id")
        print("forwardMessage FAILED:", r)
        return None
    except Exception as e:
        print("forwardMessage exception:", e)
        return None

def answer_callback(callback_query_id, text=None):
    data = {"callback_query_id": callback_query_id}
    if text: data["text"] = text
    try: requests.post(f"{API_URL}/answerCallbackQuery", data=data, timeout=3)
    except: pass

def clear_pending_updates():
    try: requests.get(f"{API_URL}/deleteWebhook?drop_pending_updates=True", timeout=5)
    except: pass

def get_updates(offset=None):
    try: return requests.get(f"{API_URL}/getUpdates", params={"timeout": 3, "offset": offset}, timeout=4).json().get("result", [])
    except: return []

# ==================== LOADING ANIMATION ====================
def animate_loading(chat_id, msg_id, base_text):
    frames = [
        f"{em('lightning')} {base_text} ⏳",
        f"{em('lightning')} {base_text} ⏳⏳",
        f"{em('lightning')} {base_text} ⏳⏳⏳",
    ]
    for f in frames:
        if msg_id: edit_message(chat_id, msg_id, f)
        time.sleep(0.6)

# ==================== MAIN BOT LIVE MESSAGE (Har 1 Ghante) ====================
def bot_live_worker():
    time.sleep(60)
    while True:
        try: send_message(ADMIN_ID, f"{em('rocket')} <b>🤖 BOT IS LIVE & RUNNING! 🤖</b> {em('rocket')}\n<i>Time: {time.strftime('%Y-%m-%d %H:%M:%S')}</i>")
        except Exception as e: print(f"Live msg error: {e}")
        time.sleep(3600)

threading.Thread(target=bot_live_worker, daemon=True).start()

# ==================== PLANS ====================
PLANS = {
    "plan_19":  {"price": 19,  "checks": 500,  "days": 0,  "name": "₹19 ➜ 500 Mail Check"},
    "plan_29":  {"price": 29,  "checks": 1000, "days": 0,  "name": "₹29 ➜ 1000 Mail Check"},
    "plan_49":  {"price": 49,  "checks": 2000, "days": 0,  "name": "₹49 ➜ 2000 Mail Check"},
    "plan_99":  {"price": 99,  "checks": -1,   "days": 10, "name": "₹99 ➜ 10 Days Unlimited"},
    "plan_199": {"price": 199, "checks": -1,   "days": 30, "name": "₹199 ➜ 1 Month Unlimited"}
}

def build_upi_link(amount, note="HARRY"):
    params = {"pa": UPI_ID, "pn": UPI_NAME, "am": f"{amount:.2f}", "cu": "INR", "tn": note}
    return "upi://pay?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)

def send_payment_qr_photo(chat_id, amount, caption, reply_markup):
    mid = None
    temp_f = f"upi_qr_{chat_id}_{int(time.time())}.jpg"
    try:
        r = requests.get(UPI_QR_URL, timeout=20)
        if r.status_code == 200 and len(r.content) > 500:
            with open(temp_f, "wb") as f: f.write(r.content)
            try:
                img = Image.open(temp_f).convert("RGB")
                png_path = f"upi_qr_{chat_id}_{int(time.time())}.png"
                img.save(png_path, "PNG", optimize=True)
                try: os.remove(temp_f)
                except: pass
                temp_f = png_path
            except Exception as e:
                print(f"Image convert error: {e}")
            safe_cap = sanitize_caption(caption)
            mid = send_photo_file(chat_id, temp_f, safe_cap, reply_markup=reply_markup, parse_mode=None)
            try: os.remove(temp_f)
            except: pass
    except Exception as e:
        print(f"UPI QR download error: {e}")
        try: os.remove(temp_f)
        except: pass
    if not mid:
        safe_cap = sanitize_caption(caption)
        mid = send_photo(chat_id, UPI_QR_URL, safe_cap, reply_markup=reply_markup, parse_mode=None)
    if not mid:
        print(f"UPI QR sendPhoto failed for {chat_id}, sending text fallback")
        send_message(chat_id, caption, reply_markup=reply_markup)
    return mid

def send_welcome(chat_id, user_first_name="User", message_id=None):
    user = get_user(chat_id)
    if user["is_blocked"]: send_message(chat_id, f"{err_emoji()} <b>You are blocked by admin.</b>"); return
    safe_name = html.escape(str(user_first_name))
    current_plan = f"{em('crown')} <b>UNLIMITED PLAN</b>" if user["is_unlimited"] else (f"{em('diamond')} <b>ACTIVE CREDITS PLAN</b>" if user["credits"] > 0 else "<b>NO ACTIVE PLAN ❌</b>")
    avail_credits = f"<b>♾️ UNLIMITED</b>" if user["is_unlimited"] else f"<b>{user['credits']}</b>"
    caption = (f"{em('spiderman')} <b>╔═══════════════════════════╗</b>\n"
               f"<b>║  👑 𝗪𝗘𝗟𝗖𝗢𝗠𝗘 𝗧𝗢 𝗛𝗔𝗥𝗥𝗬 𝗕𝗢𝗧 👑  ║</b>\n"
               f"<b>╚═══════════════════════════╝</b> {em('spiderman')}\n\n"
               f"{em('mask_red')} <b>NAME:</b> {safe_name}\n"
               f"{em('crown')} <b>PLAN:</b> {current_plan}\n"
               f"{em('lightning')} <b>CREDITS:</b> {avail_credits}\n\n"
               f"{em('crown')} <b>OWNER:</b> {OWNER_NAME}\n"
               f"{em('check')} <b>SUPPORT:</b> {ADMIN_HANDLE}\n\n"
               f"{em('rocket')} <b>SELECT AN OPTION BELOW TO START:</b>")
    if user["is_unlimited"]:
        buttons = [[{"text": "⚡ Single Mode", "callback_data": "mode_single"}, {"text": "🚀 Bulk Mode", "callback_data": "mode_bulk"}],
                   [{"text": "📊 My Status", "callback_data": "view_status"}]]
    else:
        buttons = [[{"text": "⚡ Single Mode", "callback_data": "mode_single"}, {"text": "🚀 Bulk Mode", "callback_data": "mode_bulk"}],
                   [{"text": "💎 Buy Credits", "callback_data": "buy_plans"}, {"text": "📊 My Status", "callback_data": "view_status"}],
                   [{"text": "🎁 Refer & Earn", "callback_data": "referral"}], [{"text": "🎟️ Redeem Coupon", "callback_data": "redeem_coupon"}]]
    if is_admin(chat_id): buttons.append([{"text": "🛡️ Admin Panel", "callback_data": "admin_panel"}])
    keyboard = {"inline_keyboard": buttons}
    if message_id: delete_message(chat_id, message_id)
    if not send_photo(chat_id, START_IMAGE_URL, caption, reply_markup=keyboard): send_message(chat_id, caption, reply_markup=keyboard)

def send_status(chat_id, user_first_name="User", message_id=None):
    user = get_user(chat_id); safe_name = html.escape(str(user_first_name))
    current_plan = f"{em('crown')} <b>UNLIMITED PLAN</b>" if user["is_unlimited"] else (f"{em('diamond')} <b>ACTIVE CREDITS PLAN</b>" if user["credits"] > 0 else "<b>NO ACTIVE PLAN ❌</b>")
    avail_credits = f"<b>♾️ UNLIMITED</b>" if user["is_unlimited"] else f"<b>{user['credits']}</b>"
    msg = (f"{em('money_cool')} <b>╔═══════════════════════════╗</b>\n"
           f"<b>║   📊 𝗬𝗢𝗨𝗥 𝗔𝗖𝗖𝗢𝗨𝗡𝗧 𝗦𝗧𝗔𝗧𝗨𝗦 📊  ║</b>\n"
           f"<b>╚═══════════════════════════╝</b> {em('money_cool')}\n\n"
           f"{em('mask_miles')} <b>NAME:</b> {safe_name}\n"
           f"🆔 <b>ID:</b> <code>{chat_id}</code>\n"
           f"{em('crown')} <b>PLAN:</b> {current_plan}\n"
           f"{em('lightning')} <b>CREDITS:</b> {avail_credits}\n"
           f"{em('email')} <b>MAIL CHECKS:</b> {user['mail_checks']}\n"
           f"{em('crown')} <b>OWNER:</b> {OWNER_NAME}")
    buttons = [[{"text": "🔙 Main Menu", "callback_data": "back_menu"}]]
    if not user["is_unlimited"]: buttons.insert(0, [{"text": "💎 Buy Credits", "callback_data": "buy_plans"}])
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup={"inline_keyboard": buttons})

def send_plans(chat_id, message_id=None, currency="INR"):
    user = get_user(chat_id)
    if user["is_unlimited"]:
        msg = f"{em('crown')} <b>YOU ALREADY HAVE UNLIMITED ACCESS!</b>"
        if message_id: delete_message(chat_id, message_id)
        send_message(chat_id, msg, reply_markup={"inline_keyboard": [[{"text": "🔙 Main Menu", "callback_data": "back_menu"}]]}); return
    if currency == "INR":
        price_lines = (f"{em('lightning')} <b>₹19 ➜ 500 Mail Checks</b>\n"
                       f"{em('diamond')} <b>₹29 ➜ 1,000 Mail Checks</b>\n"
                       f"{em('diamond')} <b>₹49 ➜ 2,000 Mail Checks</b>\n"
                       f"{em('crown')} <b>₹99 ➜ 10 Days Unlimited</b>\n"
                       f"{em('crown')} <b>₹199 ➜ 1 Month Unlimited</b>\n")
    else:
        usdt_prices = {k: round(v["price"] / USDT_RATE, 2) for k, v in PLANS.items()}
        price_lines = (f"{em('lightning')} <b>{usdt_prices['plan_19']} USDT ➜ 500 Mail Checks</b>\n"
                       f"{em('diamond')} <b>{usdt_prices['plan_29']} USDT ➜ 1,000 Mail Checks</b>\n"
                       f"{em('diamond')} <b>{usdt_prices['plan_49']} USDT ➜ 2,000 Mail Checks</b>\n"
                       f"{em('crown')} <b>{usdt_prices['plan_99']} USDT ➜ 10 Days Unlimited</b>\n"
                       f"{em('crown')} <b>{usdt_prices['plan_199']} USDT ➜ 1 Month Unlimited</b>\n")
    msg = (f"{em('diamond')} <b>╔═══════════════════════════╗</b>\n"
           f"<b>║  💎 𝗦𝗨𝗕𝗦𝗖𝗥𝗜𝗣𝗧𝗜𝗢𝗡 𝗣𝗟𝗔𝗡𝗦 💎  ║</b>\n"
           f"<b>╚═══════════════════════════╝</b> {em('diamond')}\n\n"
           f"{em('fire')} <b>CHOOSE A PLAN BELOW TO ADD CREDITS INSTANTLY!</b>\n\n{price_lines}\n"
           f"{em('crown')} <b>OWNER:</b> {OWNER_NAME}\n\n"
           f"👉 <b>CLICK ANY BUTTON BELOW TO PROCEED:</b>")
    if currency == "INR":
        buttons = [[{"text": "🔥 ₹19 ➜ 500 Mails", "callback_data": "buy_plan_plan_19"}],
                   [{"text": "💰 ₹29 ➜ 1000 Mails", "callback_data": "buy_plan_plan_29"}],
                   [{"text": "💰 ₹49 ➜ 2000 Mails", "callback_data": "buy_plan_plan_49"}],
                   [{"text": "⏳ ₹99 ➜ 10 Days Unlimited", "callback_data": "buy_plan_plan_99"}],
                   [{"text": "👑 ₹199 ➜ 1 Month Unlimited", "callback_data": "buy_plan_plan_199"}],
                   [{"text": "💵 Pay with USDT", "callback_data": "switch_usdt"}],
                   [{"text": "🔙 Main Menu", "callback_data": "back_menu"}]]
    else:
        usdt_prices = {k: round(v["price"] / USDT_RATE, 2) for k, v in PLANS.items()}
        buttons = [[{"text": f"🔥 {usdt_prices['plan_19']} USDT ➜ 500 Mails", "callback_data": "buy_plan_usdt_plan_19"}],
                   [{"text": f"💰 {usdt_prices['plan_29']} USDT ➜ 1000 Mails", "callback_data": "buy_plan_usdt_plan_29"}],
                   [{"text": f"💰 {usdt_prices['plan_49']} USDT ➜ 2000 Mails", "callback_data": "buy_plan_usdt_plan_49"}],
                   [{"text": f"⏳ {usdt_prices['plan_99']} USDT ➜ 10 Days Unlimited", "callback_data": "buy_plan_usdt_plan_99"}],
                   [{"text": f"👑 {usdt_prices['plan_199']} USDT ➜ 1 Month Unlimited", "callback_data": "buy_plan_usdt_plan_199"}],
                   [{"text": "💰 Pay with INR", "callback_data": "switch_inr"}],
                   [{"text": "🔙 Main Menu", "callback_data": "back_menu"}]]
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup={"inline_keyboard": buttons})

def send_referral(chat_id, message_id=None):
    user = get_user(chat_id)
    bonus = int(get_setting("referral_bonus", "20"))
    try: bot_username = requests.get(f"{API_URL}/getMe", timeout=5).json().get("result", {}).get("username", "")
    except: bot_username = "HarryCheckerBot"
    msg = (f"{em('gift')} <b>╔═══════════════════════════╗</b>\n"
           f"<b>║   🎁 𝗥𝗘𝗙𝗘𝗥 & 𝗘𝗔𝗥𝗡 🎁   ║</b>\n"
           f"<b>╚═══════════════════════════╝</b> {em('gift')}\n\n"
           f"<b>Invite friends and earn {bonus} credits per referral!</b>\n\n"
           f"<b>YOUR REFERRAL LINK:</b>\n<code>https://t.me/{bot_username}?start=REF{chat_id}</code>\n\n"
           f"<b>TOTAL REFERRALS: {user.get('mail_checks', 0)}</b>")
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup={"inline_keyboard": [[{"text": "🔙 Main Menu", "callback_data": "back_menu"}]]})

def send_payment_qr(chat_id, plan_key, message_id=None, currency="INR"):
    user = get_user(chat_id)
    if user["is_unlimited"]: send_plans(chat_id, message_id=message_id); return
    if plan_key not in PLANS: send_message(chat_id, "<b>❌ Invalid Plan</b>"); return
    plan = PLANS[plan_key]
    pending_plan_choice[chat_id] = plan_key
    if currency == "INR":
        price = plan["price"]
        caption = (f"{em('tricolor')} <b>╔═══════════════════════════╗</b>\n"
                   f"<b>║   💳 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗜𝗡𝗦𝗧𝗥𝗨𝗖𝗧𝗜𝗢𝗡𝗦 💳 ║</b>\n"
                   f"<b>╚═══════════════════════════╝</b> {em('tricolor')}\n\n"
                   f"<b>📌 SELECTED PLAN: {plan['name']}</b>\n"
                   f"<b>💰 AMOUNT TO PAY: ₹{price}</b>\n"
                   f"<b>🆔 UPI ID: <code>{UPI_ID}</code></b>\n\n"
                   f"{em('tricolor')} <b>Paytm</b> | {em('gpay')} <b>Google Pay</b> | {em('purple_pay')} <b>PhonePe</b>\n\n"
                   f"<b>⚡ INSTRUCTIONS:</b>\n"
                   f"<b>1. Scan the QR code above using any UPI App.</b>\n"
                   f"<b>2. Complete the payment of ₹{price}.</b>\n"
                   f"<b>3. Click 'I HAVE PAID ✅' below and send screenshot.</b>\n\n"
                   f"<b>{em('crown')} OWNER: {OWNER_NAME}</b>")
        keyboard = {"inline_keyboard": [[{"text": "I HAVE PAID ✅", "callback_data": f"paid_{plan_key}_{currency}"}], [{"text": "❌ CANCEL", "callback_data": "back_menu"}]]}
        if message_id: delete_message(chat_id, message_id)
        send_payment_qr_photo(chat_id, price, caption, keyboard)
    else:
        usdt_price = round(plan["price"] / USDT_RATE, 2)
        caption = (f"{em('usdt_teal')} <b>╔═══════════════════════════╗</b>\n"
                   f"<b>║  💳 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 (USDT) 💳 ║</b>\n"
                   f"<b>╚═══════════════════════════╝</b> {em('usdt_teal')}\n\n"
                   f"<b>📌 SELECTED PLAN: {plan['name']}</b>\n"
                   f"<b>💰 AMOUNT TO PAY: {usdt_price} USDT</b>\n"
                   f"<b>🆔 USDT ADDRESS: <code>{USDT_ADDRESS}</code></b>\n\n"
                   f"<b>⚡ INSTRUCTIONS:</b>\n"
                   f"<b>1. Scan the QR code above.</b>\n"
                   f"<b>2. Send {usdt_price} USDT to the address above.</b>\n"
                   f"<b>3. Click 'I HAVE PAID ✅' below and send screenshot.</b>\n\n"
                   f"<b>{em('crown')} OWNER: {OWNER_NAME}</b>")
        keyboard = {"inline_keyboard": [[{"text": "I HAVE PAID ✅", "callback_data": f"paid_{plan_key}_{currency}"}], [{"text": "❌ CANCEL", "callback_data": "back_menu"}]]}
        if message_id: delete_message(chat_id, message_id)
        mid = None
        try:
            r = requests.get(USDT_QR_URL, timeout=15)
            if r.status_code == 200 and len(r.content) > 500:
                temp_f = f"usdt_qr_{chat_id}_{int(time.time())}.jpg"
                with open(temp_f, "wb") as f: f.write(r.content)
                mid = send_photo_file(chat_id, temp_f, caption, reply_markup=keyboard)
                try: os.remove(temp_f)
                except: pass
        except: pass
        if not mid:
            mid = send_photo(chat_id, USDT_QR_URL, caption, reply_markup=keyboard)
        if not mid:
            send_message(chat_id, caption, reply_markup=keyboard)

def send_admin_panel(chat_id, message_id=None):
    if not is_admin(chat_id): return
    total_users = get_total_users(); total_mails = get_total_mail_checks()
    msg = (f"{em('crown')} <b>╔═══════════════════════════╗</b>\n"
           f"<b>║   🛡️ 𝗔𝗗𝗠𝗜𝗡 𝗣𝗔𝗡𝗘𝗟 🛡️   ║</b>\n"
           f"<b>╚═══════════════════════════╝</b> {em('crown')}\n\n"
           f"<b>👥 TOTAL USERS: {total_users}</b>\n<b>📊 TOTAL MAIL CHECKS: {total_mails}</b>\n\n"
           f"<b>SELECT AN ACTION:</b>")
    keyboard = {"inline_keyboard": [
        [{"text": "👥 Total Users", "callback_data": "admin_total_users"}],
        [{"text": "💰 User Credits", "callback_data": "admin_user_credits"}],
        [{"text": "📊 Mail Check Count", "callback_data": "admin_mail_checks"}],
        [{"text": "➕ Add Credits", "callback_data": "admin_add_credits"}],
        [{"text": "➖ Remove Credits", "callback_data": "admin_remove_credits"}],
        [{"text": "♾️ Give Unlimited", "callback_data": "admin_unlimited"}],
        [{"text": "🔍 User Info", "callback_data": "admin_user_info"}],
        [{"text": "🚫 Block User", "callback_data": "admin_block"}],
        [{"text": "✅ Unblock User", "callback_data": "admin_unblock"}],
        [{"text": "🎟️ Create Coupon", "callback_data": "admin_create_coupon"}],
        [{"text": "🎁 Set Welcome Bonus", "callback_data": "admin_set_welcome"}],
        [{"text": "🎁 Set Referral Bonus", "callback_data": "admin_set_referral"}],
        [{"text": "👑 Admin Management", "callback_data": "admin_manage_admins"}],
        [{"text": "📢 Broadcast", "callback_data": "admin_broadcast"}],
        [{"text": "🔙 MAIN MENU", "callback_data": "back_menu"}]
    ]}
    if message_id: delete_message(chat_id, message_id)
    send_message(chat_id, msg, reply_markup=keyboard)

def process_single_check(chat_id, username):
    user = get_user(chat_id)
    if not user["is_unlimited"] and user["credits"] < 1: send_plans(chat_id); return
    proc_msg_id = send_message(chat_id, f"{em('spiderman')} <b>⏳ CHECKING YOUR MAIL... PLEASE WAIT 🚀</b>")
    send_chat_action(chat_id, "typing")
    username = username.strip().lower()
    emails_to_check = [username] if "@" in username else [f"{username}@hi2.in", f"{username}@telegmail.com"]
    if not deduct_user_credits(chat_id, len(emails_to_check)):
        edit_message(chat_id, proc_msg_id, "<b>❌ INSUFFICIENT CREDITS! BUY A PLAN.</b>"); send_plans(chat_id); return
    add_mail_checks(chat_id, len(emails_to_check))
    animate_loading(chat_id, proc_msg_id, "<b>CHECKING MAIL...</b>")
    def worker(email):
        st_type, st_str = get_hi2_status(email)
        return f"<b>• {em('email')} <code>{email}</code> ➜ {st_str}</b>"
    with ThreadPoolExecutor(max_workers=2) as sub_exec:
        results = list(sub_exec.map(worker, emails_to_check))
    final_msg = (f"{em('check')} <b>✅ CHECK COMPLETED ✅</b> {em('check')}\n\n" + "\n".join(results))
    if proc_msg_id: edit_message(chat_id, proc_msg_id, final_msg)
    else: send_message(chat_id, final_msg)

# ==================== LIVE BULK CHECK (SESSION SYSTEM) ====================
def process_bulk_check(chat_id, text):
    global bulk_session_counter
    raw_emails = text.strip().split()
    emails = [x.strip().lower() for x in raw_emails if x.strip() and "@" in x]
    if not emails:
        send_message(chat_id, "<b>❌ NO VALID EMAILS PROVIDED.</b>"); return

    if len(emails) > BULK_LIMIT:
        pending_bulk[chat_id] = emails[BULK_LIMIT:]
        emails = emails[:BULK_LIMIT]
        send_message(chat_id, f"{em('explosion')} <b>BULK LIMIT 500! PEHLE 500 CHECK HO RAHE HAIN, BACHE HUE {len(pending_bulk[chat_id])} MAIL KE LIYE NICHE CONFIRM KAREIN.</b>")

    user = get_user(chat_id)
    if not user["is_unlimited"] and user["credits"] < len(emails):
        send_message(chat_id, f"<b>❌ INSUFFICIENT CREDITS! YOU HAVE {user['credits']} CREDITS LEFT BUT SENT {len(emails)} EMAILS.</b>")
        send_plans(chat_id); return

    if not deduct_user_credits(chat_id, len(emails)):
        send_message(chat_id, "<b>❌ ERROR DEDUCTING CREDITS!</b>"); return
    add_mail_checks(chat_id, len(emails))

    with bulk_session_lock:
        bulk_session_counter += 1
        session_id = bulk_session_counter

    total = len(emails)
    state = {
        "session_id": session_id,
        "total": total,
        "done": 0,
        "available": 0,
        "taken": 0,
        "error": 0,
        "msg_id": None,
        "avail_list": [],
        "taken_list": [],
        "lines": [],
        "finished": False,
    }
    bulk_sessions[session_id] = state
    last_results[chat_id] = {"available": [], "taken": [], "session_id": session_id}

    loading_text = (
        f"{em('rocket')} <b>BULK CHECK SESSION #{session_id}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 <b>Total Emails:</b> {total}\n"
        f"🟢 <b>Available:</b> 0\n"
        f"🔴 <b>Taken:</b> 0\n"
        f"📊 <b>Progress:</b> 0 / {total}\n\n"
        f"{em('lightning')} <b>LOADING... PLEASE WAIT</b> ⏳"
    )
    state["msg_id"] = send_message(chat_id, loading_text)
    send_chat_action(chat_id, "typing")

    def worker(email):
        st_type, st_str = get_hi2_status(email)
        return email, st_type, st_str

    update_every = max(1, total // 40)
    last_edit_ts = [0.0]
    edit_lock = threading.Lock()
    spinner = ["⏳", "⌛"]

    def render_and_maybe_edit(final=False):
        s = state
        done = s["done"]
        pct = int((done / s["total"]) * 100) if s["total"] else 0
        bar_len = 20
        filled = int(bar_len * done / s["total"]) if s["total"] else 0
        bar = "█" * filled + "░" * (bar_len - filled)
        sp = spinner[int(time.time()) % 2]
        if final:
            header = f"{em('check')} <b>BULK CHECK COMPLETED ✅</b>"
            tail = f"\n\n<b>📋 कुल: {s['total']} | 🟢 Available: {s['available']} | 🔴 Taken: {s['taken']} | 🟡 Error: {s['error']}</b>"
        else:
            header = f"{em('rocket')} <b>BULK CHECK SESSION #{s['session_id']}</b>"
            tail = f"\n\n{sp} <b>चेक हो रहा है... कृपया प्रतीक्षा करें ({done}/{s['total']})</b>"
        body = (
            f"{header}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📋 <b>Total:</b> {s['total']}\n"
            f"🟢 <b>Available:</b> {s['available']}\n"
            f"🔴 <b>Taken:</b> {s['taken']}\n"
            f"📊 <b>Progress:</b> {done} / {s['total']} ({pct}%)\n"
            f"<code>[{bar}]</code>{tail}"
        )
        now = time.time()
        with edit_lock:
            should = final or (now - last_edit_ts[0] >= 2.0)
            if should and s["msg_id"]:
                last_edit_ts[0] = now
                edit_message(chat_id, s["msg_id"], body)
        return body

    render_and_maybe_edit(final=False)

    try:
        with ThreadPoolExecutor(max_workers=4) as sub_exec:
            futures = [sub_exec.submit(worker, e) for e in emails]
            for fut in as_completed(futures):
                try:
                    email, st_type, st_str = fut.result()
                except Exception as ex:
                    print(f"Bulk worker error: {ex}")
                    email, st_type, st_str = "unknown", "error", f"{err_emoji()} <b>Error</b>"
                with bulk_session_lock:
                    state["done"] += 1
                    if st_type == "available":
                        state["available"] += 1
                        state["avail_list"].append(email)
                    elif st_type == "taken":
                        state["taken"] += 1
                        state["taken_list"].append(email)
                    else:
                        state["error"] += 1
                    state["lines"].append(f"<b>{em('email')} <code>{email}</code> ➜ {st_str}</b>")
                    d = state["done"]
                if d % update_every == 0 or d == total:
                    render_and_maybe_edit(final=False)
                time.sleep(0.02)
    except Exception as e:
        print(f"Bulk processing exception: {e}")

    with bulk_session_lock:
        state["finished"] = True
        avail_list = list(state["avail_list"])
        taken_list = list(state["taken_list"])
    last_results[chat_id] = {"available": avail_list, "taken": taken_list, "session_id": session_id}

    buttons = []
    if avail_list: buttons.append({"text": f"🟢 Show Available ({len(avail_list)})", "callback_data": f"show_avail_{session_id}"})
    if taken_list: buttons.append({"text": f"🔴 Show Taken ({len(taken_list)})", "callback_data": f"show_taken_{session_id}"})
    if chat_id in pending_bulk and pending_bulk[chat_id]:
        buttons.append({"text": "✅ Check Remaining Yes", "callback_data": "bulk_yes"})
        buttons.append({"text": "❌ Skip Remaining No", "callback_data": "bulk_no"})
    kb = {"inline_keyboard": [buttons]} if buttons else None

    final_body = (
        f"{em('check')} <b>BULK CHECK COMPLETED ✅</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 <b>Total:</b> {total}\n"
        f"🟢 <b>Available:</b> {len(avail_list)}\n"
        f"🔴 <b>Taken:</b> {len(taken_list)}\n"
        f"📊 <b>Progress:</b> {total} / {total} (100%)\n\n"
        f"<b>👇 नीचे बटन से Available / Taken देखें</b>"
    )
    if state["msg_id"]:
        edit_message(chat_id, state["msg_id"], final_body, reply_markup=kb)
    else:
        send_message(chat_id, final_body, reply_markup=kb)

def handle_single_update(update, user_modes):
    if "callback_query" in update:
        cq = update["callback_query"]; cq_id = cq["id"]; answer_callback(cq_id)
        chat_id = cq.get("message", {}).get("chat", {}).get("id"); msg_id = cq.get("message", {}).get("message_id")
        if not chat_id: return
        data = cq.get("data", ""); from_user = cq.get("from", {}); first_name = from_user.get("first_name", "User")

        if data == "show_avail" or data.startswith("show_avail_"):
            sid = None
            if data.startswith("show_avail_"):
                try: sid = int(data.split("_")[2])
                except: sid = None
            res = last_results.get(chat_id, {})
            av = res.get("available", [])
            if sid and sid in bulk_sessions:
                av = bulk_sessions[sid].get("avail_list", [])
            if not av: send_message(chat_id, "<b>No available emails found.</b>"); return
            txt = f"{em('check')} <b>Available Emails ({len(av)}):</b>\n\n" + "\n".join(f"• <code>{x}</code>" for x in av)
            send_message(chat_id, txt[:4000]); return
        if data == "show_taken" or data.startswith("show_taken_"):
            sid = None
            if data.startswith("show_taken_"):
                try: sid = int(data.split("_")[2])
                except: sid = None
            res = last_results.get(chat_id, {})
            tk = res.get("taken", [])
            if sid and sid in bulk_sessions:
                tk = bulk_sessions[sid].get("taken_list", [])
            if not tk: send_message(chat_id, "<b>No taken emails found.</b>"); return
            txt = f"{em('mask_red')} <b>Taken Emails ({len(tk)}):</b>\n\n" + "\n".join(f"• <code>{x}</code>" for x in tk)
            send_message(chat_id, txt[:4000]); return

        if data == "bulk_yes":
            remaining = pending_bulk.pop(chat_id, [])
            if remaining:
                send_message(chat_id, f"{em('rocket')} <b>CHECKING REMAINING {len(remaining)} EMAILS...</b>")
                executor.submit(process_bulk_check, chat_id, " ".join(remaining))
            else: send_message(chat_id, "<b>No remaining emails.</b>")
            return
        if data == "bulk_no":
            pending_bulk.pop(chat_id, None)
            send_message(chat_id, "<b>❌ Remaining emails skipped.</b>")
            return

        if data == "admin_panel":
            if is_admin(chat_id): send_admin_panel(chat_id, message_id=msg_id)
            return
        if data == "admin_total_users":
            if is_admin(chat_id): send_message(chat_id, f"<b>👥 Total Users: {get_total_users()}</b>")
            return
        if data == "admin_user_credits":
            if is_admin(chat_id):
                rows = get_user_credits_list(); lines = ["<b>💰 User Credits:</b>"]
                for uid, credits, is_unl, checks in rows[:20]:
                    status = "♾️" if is_unl else credits
                    lines.append(f"<code>{uid}</code> ➜ {status}")
                send_message(chat_id, "\n".join(lines))
            return
        if data == "admin_mail_checks":
            if is_admin(chat_id): send_message(chat_id, f"<b>📊 Total Mail Checks: {get_total_mail_checks()}</b>")
            return
        if data == "admin_user_info":
            if is_admin(chat_id):
                update_user_state(chat_id, "admin_wait_user_info")
                send_message(chat_id, "<b>🔍 Send User ID to get full info:</b>")
            return
        if data == "admin_add_credits":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_user_add_credits"); send_message(chat_id, "<b>Send User ID and Amount (Format: UserID Amount):</b>")
            return
        if data == "admin_remove_credits":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_user_remove_credits"); send_message(chat_id, "<b>Send User ID and Amount (Format: UserID Amount):</b>")
            return
        if data == "admin_unlimited":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_user_unlimited"); send_message(chat_id, "<b>Send User ID and Days (Format: UserID Days, 0 for lifetime):</b>")
            return
        if data == "admin_block":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_user_block"); send_message(chat_id, "<b>Send User ID to block:</b>")
            return
        if data == "admin_unblock":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_user_unblock"); send_message(chat_id, "<b>Send User ID to unblock:</b>")
            return
        if data == "admin_create_coupon":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_coupon_code"); send_message(chat_id, "<b>Send Coupon Code, Credits, Limit (Format: CODE CREDITS LIMIT):</b>")
            return
        if data == "admin_set_welcome":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_set_welcome"); send_message(chat_id, "<b>Send new Welcome Bonus:</b>")
            return
        if data == "admin_set_referral":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_set_referral"); send_message(chat_id, "<b>Send new Referral Bonus:</b>")
            return
        if data == "admin_manage_admins":
            if is_admin(chat_id):
                admins = get_admins(); msg = "<b>👑 Admins:</b>\n" + "\n".join(f"<code>{a}</code>" for a in admins)
                msg += "\n\n<b>Send ID to add admin, or 'REMOVE ID' to remove:</b>"
                update_user_state(chat_id, "admin_wait_manage_admins"); send_message(chat_id, msg)
            return
        if data == "admin_broadcast":
            if is_admin(chat_id): update_user_state(chat_id, "admin_wait_broadcast"); send_message(chat_id, "<b>Send Broadcast Message:</b>")
            return
        if data == "buy_plans": send_plans(chat_id, message_id=msg_id)
        elif data == "switch_usdt": send_plans(chat_id, message_id=msg_id, currency="USDT")
        elif data == "switch_inr": send_plans(chat_id, message_id=msg_id, currency="INR")
        elif data == "view_status": send_status(chat_id, user_first_name=first_name, message_id=msg_id)
        elif data == "referral": send_referral(chat_id, message_id=msg_id)
        elif data == "redeem_coupon": update_user_state(chat_id, "awaiting_coupon"); send_message(chat_id, "<b>Send coupon code:</b>"); return
        elif data.startswith("buy_plan_"):
            plan_key = data.replace("buy_plan_", ""); currency = "INR"
            if plan_key.startswith("usdt_"): currency = "USDT"; plan_key = plan_key.replace("usdt_", "")
            send_payment_qr(chat_id, plan_key, message_id=msg_id, currency=currency)
        elif data.startswith("paid_"):
            rest = data[len("paid_"):]
            parts = rest.rsplit("_", 1)
            if len(parts) == 2:
                plan_key, currency = parts[0], parts[1]
            else:
                plan_key, currency = rest, "INR"
            if plan_key not in PLANS:
                plan_key = pending_plan_choice.get(chat_id, plan_key)
            pending_plan_choice[chat_id] = plan_key
            update_user_state(chat_id, f"awaiting_proof_{plan_key}_{currency}")
            delete_message(chat_id, msg_id); send_message(chat_id, "<b>SEND PAYMENT SCREENSHOT BELOW 👇🏻</b>"); return
        elif data.startswith("approve_"):
            try:
                rest = data[len("approve_"):]
                m = re.match(r"^(\d+)_(.+)$", rest)
                if not m:
                    print(f"[APPROVE] Bad callback_data: {data}")
                    send_message(chat_id, f"<b>❌ Invalid approve data: {data}</b>"); return
                target_user_id = int(m.group(1)); plan_key = m.group(2)
                if plan_key not in PLANS and f"plan_{plan_key}" in PLANS:
                    plan_key = f"plan_{plan_key}"
            except Exception as e:
                print(f"[APPROVE] Parse error: {e} | data={data}")
                return
            if plan_key not in PLANS:
                print(f"[APPROVE] Unknown plan: {plan_key}")
                send_message(chat_id, f"<b>❌ Unknown plan: {plan_key}</b>"); return
            plan = PLANS[plan_key]
            try:
                add_user_credits(target_user_id, plan["checks"], plan.get("days", 0))
                u_after = get_user(target_user_id)
                checks_text = "UNLIMITED" if plan["checks"] == -1 else f"{plan['checks']} Mail Check"
                print(f"[APPROVE] User {target_user_id} approved for {plan_key} -> credits={u_after['credits']} unlimited={u_after['is_unlimited']}")
                send_message(target_user_id, (
                    f"{em('check')} <b>🎉 PAYMENT APPROVED!</b>\n\n"
                    f"<b>PLAN ACTIVATED: {plan['name']}</b>\n"
                    f"<b>CREDITS ADDED: {checks_text}</b>\n\n"
                    f"{em('crown')} <b>OWNER:</b> {OWNER_NAME}\n"
                    f"{em('check')} <b>SUPPORT:</b> {ADMIN_HANDLE}"
                ))
                if msg_id:
                    edit_message(chat_id, msg_id, f"<b>✅ APPROVED USER <code>{target_user_id}</code> FOR {plan['name']}</b>")
                else:
                    send_message(chat_id, f"<b>✅ APPROVED USER <code>{target_user_id}</code> FOR {plan['name']}</b>")
            except Exception as e:
                print(f"[APPROVE] DB/message error: {e}")
                send_message(chat_id, f"<b>❌ Approve error: {e}</b>")
        elif data.startswith("reject_"):
            try:
                target_user_id = int(data[len("reject_"):])
            except Exception as e:
                print(f"[REJECT] Parse error: {e} | data={data}")
                return
            print(f"[REJECT] User {target_user_id} rejected")
            send_message(target_user_id, (
                f"{em('warning')} <b>❌ PAYMENT REJECTED BY ADMIN!</b>\n\n"
                f"<b>अगर आपने पेमेंट किया है तो एडमिन से संपर्क करें:</b>\n"
                f"<b>Admin:</b> {ADMIN_HANDLE}\n"
                f"<b>Admin ID:</b> <code>{ADMIN_ID}</code>\n\n"
                f"{em('crown')} <b>OWNER:</b> {OWNER_NAME}"
            ))
            if msg_id:
                edit_message(chat_id, msg_id, f"<b>❌ REJECTED USER <code>{target_user_id}</code></b>")
            else:
                send_message(chat_id, f"<b>❌ REJECTED USER <code>{target_user_id}</code></b>")
        elif data == "mode_single":
            user = get_user(chat_id)
            if not user["is_unlimited"] and user["credits"] < 1: send_plans(chat_id, message_id=msg_id)
            else:
                user_modes[chat_id] = "single"; delete_message(chat_id, msg_id)
                send_message(chat_id, f"{em('spiderman')} <b>Send mail 👇🏻</b>")
        elif data == "mode_bulk":
            user = get_user(chat_id)
            if not user["is_unlimited"] and user["credits"] < 1: send_plans(chat_id, message_id=msg_id)
            else:
                user_modes[chat_id] = "bulk"; delete_message(chat_id, msg_id)
                send_message(chat_id, f"{em('spiderman')} <b>Send mail line by line 👇🏻</b>")
        elif data == "back_menu":
            user_modes[chat_id] = None; send_welcome(chat_id, user_first_name=first_name, message_id=msg_id)

    elif "message" in update:
        msg = update["message"]; chat_id = msg["chat"]["id"]; user = get_user(chat_id)
        text = msg.get("text", ""); from_user = msg.get("from", {}); first_name = from_user.get("first_name", "User")
        if user["is_blocked"]: send_message(chat_id, "<b>🚫 You are blocked by admin.</b>"); return

        if is_admin(chat_id) and user["state"].startswith("admin_"):
            state = user["state"]
            if state == "admin_wait_user_info":
                try:
                    uid = int(text.strip()); u = get_user(uid)
                    plan_txt = "♾️ Unlimited" if u["is_unlimited"] else "Credits Plan"
                    msg_info = (f"{em('mask_miles')} <b>USER INFO</b>\n\n"
                                f"🆔 <b>ID:</b> <code>{uid}</code>\n"
                                f"{em('money_bag')} <b>Credits:</b> {u['credits']}\n"
                                f"{em('crown')} <b>Plan:</b> {plan_txt}\n"
                                f"{em('email')} <b>Mail Checks:</b> {u['mail_checks']}\n"
                                f"🚫 <b>Blocked:</b> {u['is_blocked']}")
                    send_message(chat_id, msg_info)
                except: send_message(chat_id, "<b>❌ Format: UserID</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_user_add_credits":
                try:
                    uid, amt = text.split(); add_user_credits(int(uid), int(amt))
                    send_message(chat_id, f"<b>✅ Added {amt} credits to {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID Amount</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_user_remove_credits":
                try:
                    uid, amt = text.split(); add_user_credits(int(uid), -int(amt))
                    send_message(chat_id, f"<b>✅ Removed {amt} credits from {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID Amount</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_user_unlimited":
                try:
                    uid, days = text.split(); add_user_credits(int(uid), -1, int(days))
                    send_message(chat_id, f"<b>✅ Unlimited {days} days to {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID Days (0 = lifetime)</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_user_block":
                try:
                    uid = int(text.strip()); set_user_blocked(uid, True)
                    send_message(chat_id, f"<b>✅ Blocked {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_user_unblock":
                try:
                    uid = int(text.strip()); set_user_blocked(uid, False)
                    send_message(chat_id, f"<b>✅ Unblocked {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_coupon_code":
                try:
                    parts = text.split(); code = parts[0]; credits = int(parts[1]); limit = int(parts[2]) if len(parts) > 2 else 1
                    create_coupon(code, credits, limit)
                    coupon_msg = (f"🎟️ <b>NEW COUPON CREATED</b> 🎟️\n"
                                  f"━━━━━━━━━━━━━━━━━━\n"
                                  f"🔑 <b>Code:</b> <code>{code}</code>\n"
                                  f"💰 <b>Credits:</b> {credits}\n"
                                  f"👥 <b>Max Uses:</b> {limit}\n"
                                  f"━━━━━━━━━━━━━━━━━━\n"
                                  f"⚡ Redeem it in the bot now!")
                    send_message(chat_id, coupon_msg)
                except: send_message(chat_id, "<b>❌ Format: CODE CREDITS LIMIT</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_set_welcome":
                try:
                    set_setting("welcome_bonus", int(text.strip())); send_message(chat_id, f"<b>✅ Welcome bonus set to {text.strip()}</b>")
                except: send_message(chat_id, "<b>❌ Invalid number</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_set_referral":
                try:
                    set_setting("referral_bonus", int(text.strip())); send_message(chat_id, f"<b>✅ Referral bonus set to {text.strip()}</b>")
                except: send_message(chat_id, "<b>❌ Invalid number</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_manage_admins":
                try:
                    if text.upper().startswith("REMOVE "):
                        uid = int(text.split()[1])
                        if remove_admin(uid): send_message(chat_id, f"<b>✅ Admin removed: {uid}</b>")
                        else: send_message(chat_id, f"<b>❌ Cannot remove admin {uid}</b>")
                    else:
                        uid = int(text.strip()); add_admin(uid); send_message(chat_id, f"<b>✅ Admin added: {uid}</b>")
                except: send_message(chat_id, "<b>❌ Format: UserID or REMOVE UserID</b>")
                update_user_state(chat_id, ""); return
            elif state == "admin_wait_broadcast":
                users = get_all_users(); count = 0
                for u in users:
                    if send_message(u, f"<b>📢 ADMIN BROADCAST</b>\n\n{text}"): count += 1
                    time.sleep(0.05)
                send_message(chat_id, f"<b>✅ Broadcast sent to {count} users!</b>")
                update_user_state(chat_id, ""); return

        if user["state"] == "awaiting_coupon":
            result = redeem_coupon(text.strip(), chat_id); send_message(chat_id, f"<b>{result}</b>")
            update_user_state(chat_id, ""); return

        if user["state"].startswith("awaiting_proof_"):
            parts = user["state"].replace("awaiting_proof_", "").rsplit("_", 1)
            if len(parts) == 2:
                plan_key, currency = parts[0], parts[1]
            else:
                plan_key, currency = parts[0], "INR"
            if plan_key not in PLANS:
                plan_key = pending_plan_choice.get(chat_id, plan_key)
            if "photo" in msg or "document" in msg:
                update_user_state(chat_id, "")
                send_message(chat_id, "<b>PAYMENT VERIFICATION PENDING, WAIT FOR ADMIN APPROVAL ✅</b>")

                safe_name = html.escape(str(first_name))
                username_val = f"@{from_user.get('username')}" if from_user.get("username") else "N/A"
                plan = PLANS.get(plan_key, {"name": "Unknown", "price": 0})
                price_str = f"₹{plan['price']}" if currency == "INR" else f"{round(plan['price'] / USDT_RATE, 2)} USDT"

                try:
                    fr = requests.post(
                        f"{API_URL}/forwardMessage",
                        data={"chat_id": ADMIN_ID, "from_chat_id": chat_id, "message_id": msg["message_id"]},
                        timeout=15,
                    ).json()
                    if fr.get("ok"):
                        print(f"[SS] Forward OK to admin from user {chat_id}")
                    else:
                        print(f"[SS] Forward FAILED: {fr}")
                except Exception as e:
                    print(f"[SS] Forward exception: {e}")

                admin_text = (
                    f"<b>🚨 NEW PAYMENT REQUEST</b>\n\n"
                    f"<b>• User:</b> {safe_name}\n"
                    f"<b>• Username:</b> {username_val}\n"
                    f"<b>• User ID:</b> <code>{chat_id}</code>\n"
                    f"<b>• Plan:</b> {plan['name']}\n"
                    f"<b>• Currency:</b> {currency}\n"
                    f"<b>• Price:</b> {price_str}\n\n"
                    f"<b>⬆️ Screenshot ऊपर भेजा गया है</b>"
                )
                keyboard = {"inline_keyboard": [[
                    {"text": "Approve ✅", "callback_data": f"approve_{chat_id}_{plan_key}"},
                    {"text": "Reject ❌", "callback_data": f"reject_{chat_id}"}
                ]]}
                mid_btn = send_message(ADMIN_ID, admin_text, reply_markup=keyboard, timeout=20)
                if mid_btn:
                    print(f"[SS] Admin button message sent OK (mid={mid_btn}) for user {chat_id}")
                else:
                    print(f"[SS] Admin button message FAILED for user {chat_id}")
            else:
                send_message(chat_id, "<b>⚠️ PLEASE SEND A PHOTO SCREENSHOT OF YOUR PAYMENT.</b>")
        elif text == "/start" or text == "/help":
            user_modes[chat_id] = None; send_welcome(chat_id, user_first_name=first_name)
        elif text.startswith("/broadcast"):
            if is_admin(chat_id):
                bcast_msg = text.replace("/broadcast", "").strip()
                if not bcast_msg: send_message(chat_id, "<b>Usage: /broadcast Your message here</b>")
                else:
                    users = get_all_users(); count = 0
                    for u in users:
                        if send_message(u, f"<b>📢 ADMIN BROADCAST</b>\n\n{bcast_msg}"): count += 1
                        time.sleep(0.05)
                    send_message(chat_id, f"<b>✅ Broadcast sent to {count} users!</b>")
            else: send_message(chat_id, "<b>🚫 You are not authorized to use this command.</b>")
        elif text and not text.startswith("/"):
            current_mode = user_modes.get(chat_id)
            if current_mode is None: send_welcome(chat_id, user_first_name=first_name)
            elif current_mode == "single": executor.submit(process_single_check, chat_id, text)
            elif current_mode == "bulk": executor.submit(process_bulk_check, chat_id, text)

def run_bot():
    clear_pending_updates()
    print(f"{fg_green}╔═══━━━───〔 ✦ 〕───━━━═══╗\n║  𝗛𝗔𝗥𝗥𝗬 𝗠𝗔𝗜𝗟 𝗕𝗢𝗧 (PREMIUM) ║\n╚═══━━━───〔 ✦ 〕───━━━═══╝{reset}")
    last_update_id = 0; user_modes = {}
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
            print(f"\n{fg_red}{bold}[!] Bot shutting down...{reset}"); break
        except Exception as e:
            print(f"{fg_red}{bold}[!] Exception caught: {e}{reset}"); time.sleep(1)

if __name__ == "__main__":
    if os.name == 'nt': os.system('cls')
    else: os.system('clear')
    run_bot()
