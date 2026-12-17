import asyncio
import io
import json
import os
import random
import re
import time
import uuid
import aiosqlite
import aiohttp
import qrcode
from telethon import TelegramClient, events
from telethon.errors import (
    FloodWaitError,
    PeerFloodError,
    SlowModeWaitError,
    ChatWriteForbiddenError,
    UserBannedInChannelError,
)
from telethon.extensions import html as tl_html
from telethon.sessions import StringSession

# ==================== CONFIG ====================
API_ID = 33984359
API_HASH = "a5439d15981246ee4ab1da3de4a03e53"
SESSION_STRING = os.environ.get("SESSION_STRING", "")

BOT_TOKEN = "9219863135:AAEOGyYeWZqKDiEbKGKHjNfeMWSDIeF71M4"
BOT_USERNAME = "@Sk_Store_robot"
BOT_LINK = "https://t.me/Sk_Store_robot"

ADMIN_ID = 9206199199
SUPPORT_USERNAME = "@Tgshopssupport"
BINANCE_PAY_ID = "155877593"
USDT_BEP20_ADDRESS = "0x3384135fffbdd571cba0b1770d137749340ae812"

# Force Join & Mode 1A (Channel Forwarder)
FORCE_JOIN_CHANNEL = "@Mod_appsse"
FORCE_JOIN_LINK = "https://t.me/Mod_appsse"
SOURCE_CHANNEL = "nanipremiumglobal"
TARGET_CHANNEL = "Mod_appsse"

# ==================== MODE 1B: MULTI-GROUP POSTER CONFIG ====================
TARGET_GROUPS = [
    "@GroupOfSellersandBuyers",
    "@sellers_buyers_place",
    "@buyingandsellingigandfb",
    "@instaAccountbuying",
    "@usdtbuysellgroups",
    "@igcustomers",
    "@OTC_GIFT_GROUP",
    "@USA_Buying_Selling_Pages_Market",
    "@cryptoworldgemsgroup",
    "@gmailbuyandsellzeus",
    "@buying_selling_escrow",
    "@Sell_buyG",
    "@infinityonline88",
    # Naye 18 groups
    "@earn_moree_money",
    "@VIPRedBull",
    "@exchange_pro_share",
    "@INDIANP2PESCROW",
    "@Indian_Business_Group",
    "@BTC_5_BTCM",
    "@CryptoEarningsG",
    "@ONLINE_EARNING_APPS02",
    "@usdtp2pindian",
    "@linkssharefree2",
    "@EARNING_MONEY_PAYTM_GOOGLE_PAY",
    "@Upworkk",
    "@youtubesub4sub90",
    "@bitcoin_england",
    "@only_traff",
    "@smmpanelsuppliers",
    "@insta1reklama",
    "@instagram_advencement",
]

# Exact Price List (Normal Markdown)
GROUP_POST_MESSAGE = f"""**SK STORE — PREMIUM SHOP**

🛒 **Products** | 💸 **Price**
─────────────────────
• **Muse AI** — 1B token - $0.15
• **Capcut Pro** — 7D (FW) - $0.16 | 30D (FW) - $1.25 | Admin team 30D (FW) - $7.15
• **Chat GPT** — Plus 30D (FW) - $8.3
• **Express VPN** — 3D (FW) - $0.15 | 30D (FW) - $1.3
• **Nord VPN** — 7D (FW) - $0.25 | 30D (FW) - $1.0
• **HMA VPN** — 7D (FW) - $0.2 | 30D (FW) - $0.9
• **IPVanish VPN** — 7D (FW) - $0.2
• **Proton VPN** — 7D (FW) - $0.2
• **Canva** — Slot Pro 30D (FW) - $0.79 | Slot Pro 1Year (FW) - $4.05
• **Meitu** — SVIP+ 7D (FW) - $0.78
• **Wink** — 7D (FW) - $0.68 | 30D (FW) - $3.74 | 90D (FW) - $9.0
• **Duolingo** — Super 2Month (FW) - $1.26 | Super 6Month (FW) - $6.61
• **API AI** — From $0.6

**AND MANY PRODUCTS CHEAP PRICE IN BOT**
🤖 Bot: {BOT_USERNAME}
📩 Support: {SUPPORT_USERNAME}"""

# Balanced Speed + Anti-Flood Timings (Seconds mein)
MIN_DELAY = 20          # Do groups ke beech minimum gap
MAX_DELAY = 35          # Do groups ke beech maximum gap
CYCLE_GAP = 1500        # 25 minutes per cycle
CYCLE_JITTER_MIN = 30   # +30s random extra gap
CYCLE_JITTER_MAX = 90   # +90s random extra gap
NEXT_DAY_COOLDOWN = 86400  # 24 hours cooldown agar group mein error theek na ho

# Bridge Config (Hidden from user)
BRIDGE_BOT_USERNAME = "NaniAuto_bot"  # bina @ ke

DB_FILE = "store_bot.db"
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# Global state (Isolated per request via Lock)
bridge_lock = asyncio.Lock()
current_requester = None   # {"user_id": int, "chat_id": int}
last_bridge_event_time = 0.0
bridge_msg_map = {}        # (user_id, bridge_msg_id) -> telethon message object
bot_http_session = None

# Per-group state tracking: group -> timestamp when next post is allowed
group_next_allowed = {}

# ==================== EXACT EMOJI MAP ====================
PRODUCT_EMOJI_MAP = {
    "muse ai topup": "Ⓜ️",
    "http proxies": "♾️",
    "chatgpt": "🤖",
    "codex": "⚙️",
    "claude api": "🧠",
    "deepseek": "🐋",
    "cursor": "⬛",
    "genspark": "✨",
    "xbox": "🎮",
    "minimax": "📊",
    "muse ai": "Ⓜ️",
    "gamma": "🟪",
    "elevenlabs": "⏸️",
    "suno": "🎵",
    "kling": "🎬",
    "heygen": "🎥",
    "capcut": "✂️",
    "meitu": "💗",
    "wink": "😉",
    "adobe": "🎨",
    "xingtu": "🟢",
    "gpm": "🕵️",
    "canva": "🖌️",
    "picsart": "🅿️",
    "open art": "♾️",
    "photoroom": "📸",
    "freepik": "👑",
    "figma": "🎯",
    "autodesk": "🅰️",
    "express vpn": "🛡️",
    "nordvpn": "🔵",
    "surfshark": "🦈",
    "proton vpn": "💜",
    "pia vpn": "🔒",
    "purevpn": "🟣",
    "hotspot shield": "🛡️",
    "netflix": "🍿",
    "quillbot": "🤖",
    "iqiyi": "🟢",
    "microsoft": "🪟",
    "zoom": "📹",
    "notion": "📝",
    "grammarly": "🇬",
    "linkedin": "💼",
    "kahoot": "🇰",
    "quizlet": "🇶",
    "skillshare": "🎓",
    "scribd": "📚",
    "elsa": "🗣️",
    "coursera": "🎓",
    "hotmail": "📧",
    "apple id": "🍎",
    "kaspersky": "🇰",
    "claude": "🟧",
    "google ai": "💎",
    "manus": "✋",
    "cuty ai": "🌈",
    "lovable": "💗",
    "veo3": "🅰️",
    "veo4": "🅰️",
    "dreamina": "✨",
    "higgsfield": "🟡",
    "lart": "🇱",
    "akool": "🔮",
    "seedance": "⬛",
    "hma vpn": "🛡️",
    "ipvanish": "🔒",
    "cyberghost": "👻",
    "x-vpn": "🇽",
    "spotify": "🎵",
    "amazon prime": "🅰️",
    "facebook": "📘",
    "discord": "💬",
    "duolingo": "🦉",
    "tradingview": "📈",
    "gmail": "📧",
    "icloud": "🍎",
    "jetbrains": "💻",
    "ilovepdf": "📄",
}


# ==================== HELPERS ====================
def color_btn(text, callback_data=None, url=None, style=None):
    btn = {"text": text}
    if callback_data:
        btn["callback_data"] = callback_data
    elif url:
        btn["url"] = url
    if style:
        btn["style"] = style  # 'success' (Green), 'danger' (Red), 'primary' (Blue)
    return btn


def add_matching_emoji(btn_text: str) -> str:
    low = btn_text.lower()
    if btn_text and ord(btn_text[0]) > 127:
        return btn_text
    for key, emoji in PRODUCT_EMOJI_MAP.items():
        if key in low:
            return f"{emoji} {btn_text}"
    return btn_text


def sanitize_bridge_text(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"@?NaniAuto_bot", BOT_USERNAME, text, flags=re.IGNORECASE)
    cleaned = re.sub(r"@?Nani\s*Premium\s*Bot", "SK Store", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"@?Nani\s*Premium\s*Shop", "SK Store", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"https?://t\.me/NaniAuto_bot\S*", BOT_LINK, cleaned, flags=re.IGNORECASE)
    return cleaned


def msg_to_html(msg) -> str:
    raw = msg.raw_text or ""
    if not raw:
        return ""
    try:
        html_text = tl_html.unparse(raw, msg.entities or [])
    except Exception:
        html_text = raw
    return sanitize_bridge_text(html_text)


def build_mirrored_keyboard(msg, user_id: int):
    if not msg.buttons:
        return None

    raw_text = msg.raw_text or ""
    product_stocks = []
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    for i in range(len(lines) - 1):
        if "stock:" in lines[i + 1].lower():
            m = re.search(r"stock:\s*(\d+)", lines[i + 1], flags=re.IGNORECASE)
            if m:
                sval = int(m.group(1))
                pname = re.sub(r"^[^\w]+", "", lines[i]).strip().lower()
                product_stocks.append((pname, sval))

    keyboard = []
    flat_btn_idx = 0

    for r_idx, row in enumerate(msg.buttons):
        new_row = []
        for c_idx, btn in enumerate(row):
            btxt = (btn.text or "").strip()
            low = btxt.lower()

            if "back to menu" in low:
                new_row.append(color_btn("⬅️ Back to Menu", callback_data="back_menu", style="primary"))
                continue

            if "top up" in low or "deposit" in low:
                new_row.append(color_btn("💲 Top up Wallet", callback_data="wallet_topup", style="primary"))
                continue

            if "history" in low:
                new_row.append(color_btn("🗓 Purchase History", callback_data="history", style="primary"))
                continue

            if "affiliate" in low:
                new_row.append(color_btn("🤝 Affiliate Program", callback_data=f"br_{msg.id}_{r_idx}_{c_idx}", style="primary"))
                continue

            if "api" == low or "my api" in low:
                new_row.append(color_btn("⚙️ My API", callback_data=f"br_{msg.id}_{r_idx}_{c_idx}", style="primary"))
                continue

            display_txt = add_matching_emoji(btxt)

            matched_stock = None
            if flat_btn_idx < len(product_stocks):
                matched_stock = product_stocks[flat_btn_idx][1]
            else:
                b_clean = re.sub(r"^[^\w]+", "", btxt).replace("...", "").strip().lower()
                for pname, sval in product_stocks:
                    if pname.startswith(b_clean):
                        matched_stock = sval
                        break

            if matched_stock is not None:
                bstyle = "danger" if matched_stock == 0 else "success"
            elif "(0)" in btxt or "sold out" in low or "🔴" in btxt:
                bstyle = "danger"
            elif "cancel" in low:
                bstyle = "danger"
            else:
                bstyle = "success"

            cb_id = f"br_{msg.id}_{r_idx}_{c_idx}"
            new_row.append(color_btn(display_txt, callback_data=cb_id, style=bstyle))
            flat_btn_idx += 1

        if new_row:
            keyboard.append(new_row)

    bridge_msg_map[(user_id, msg.id)] = msg
    return {"inline_keyboard": keyboard}


def get_message_variants(base_msg: str):
    """
    Group ki restriction ke according message ke 3 variants banata hai:
    1. Original (with bold & @usernames)
    2. Plain text (bina ** markdown ke)
    3. Safe text (bina links aur @mentions ke)
    """
    plain = base_msg.replace("**", "")
    no_links = re.sub(r"https?://\S+", "", plain)
    no_links = re.sub(r"@([A-Za-z0-9_]+)", r"\1", no_links)
    no_links = re.sub(r"\n{3,}", "\n\n", no_links).strip()
    return [
        ("original", base_msg),
        ("plain", plain),
        ("no_links", no_links),
    ]


# ==================== DATABASE ====================
async def init_db():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance REAL DEFAULT 0.0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS deposits (
                order_id TEXT PRIMARY KEY,
                user_id INTEGER,
                method TEXT,
                amount REAL,
                status TEXT
            )
        """)
        await db.commit()


def generate_qr(data: str) -> bytes:
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


# ==================== TELEGRAM BOT API ====================
async def tg_post(session, method, payload):
    async with session.post(f"{API_URL}/{method}", json=payload) as resp:
        return await resp.json()


async def setup_bot_menu_button(session):
    await tg_post(session, "setMyCommands", {
        "commands": [
            {"command": "start", "description": "🚀 Start / Open Store Menu"},
            {"command": "menu", "description": "🛒 Browse Products"},
        ]
    })
    await tg_post(session, "setChatMenuButton", {
        "menu_button": {"type": "commands"}
    })


async def send_formatted_msg(session, chat_id, html_text, reply_markup=None):
    if not html_text:
        return None
    payload = {
        "chat_id": chat_id,
        "text": html_text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    res = await tg_post(session, "sendMessage", payload)
    if not res.get("ok"):
        payload.pop("parse_mode", None)
        payload["text"] = re.sub(r"<[^>]+>", "", html_text)
        res = await tg_post(session, "sendMessage", payload)
    return res


async def send_start_reply_keyboard(session, chat_id):
    await tg_post(session, "sendMessage", {
        "chat_id": chat_id,
        "text": "✨ <b>SK Store Ready!</b> Niche diye gaye button se kabhi bhi menu kholein.",
        "parse_mode": "HTML",
        "reply_markup": {
            "keyboard": [[{"text": "🚀 Start Menu"}]],
            "resize_keyboard": True,
            "is_persistent": True,
        },
    })


async def send_photo_bytes(session, chat_id, photo_bytes, caption, reply_markup=None):
    data = aiohttp.FormData()
    data.add_field("chat_id", str(chat_id))
    data.add_field("caption", caption)
    data.add_field("parse_mode", "HTML")
    if reply_markup:
        data.add_field("reply_markup", json.dumps(reply_markup))
    data.add_field("photo", photo_bytes, filename="qr.png", content_type="image/png")
    async with session.post(f"{API_URL}/sendPhoto", data=data) as resp:
        return await resp.json()


async def is_user_joined(session, user_id) -> bool:
    try:
        res = await tg_post(session, "getChatMember", {
            "chat_id": FORCE_JOIN_CHANNEL,
            "user_id": user_id,
        })
        if res.get("ok"):
            return res["result"].get("status", "") in ("creator", "administrator", "member", "restricted")
    except Exception:
        pass
    return False


async def send_force_join_prompt(session, chat_id):
    markup = {
        "inline_keyboard": [
            [color_btn("📢 Join Channel", url=FORCE_JOIN_LINK, style="primary")],
            [color_btn("✅ Verify Joined", callback_data="verify_join", style="success")],
        ]
    }
    await send_formatted_msg(
        session,
        chat_id,
        "🔒 <b>Channel Join Required</b>\n\n"
        "Bot use karne se pehle hamara channel join karein, phir <b>Verify Joined</b> par click karein:",
        markup,
    )


# ==================== ISOLATED BRIDGE EXECUTOR ====================
async def run_bridge_action(user_id: int, chat_id: int, action_coro):
    global current_requester, last_bridge_event_time
    async with bridge_lock:
        current_requester = {"user_id": user_id, "chat_id": chat_id}
        last_bridge_event_time = 0.0
        try:
            await action_coro()
            start_t = time.monotonic()
            while True:
                await asyncio.sleep(0.25)
                now = time.monotonic()
                if last_bridge_event_time > 0:
                    if (now - last_bridge_event_time) >= 1.5:
                        break
                elif (now - start_t) >= 6.0:
                    break
        finally:
            current_requester = None


async def relay_bridge_message(message):
    global current_requester, last_bridge_event_time, bot_http_session
    if not current_requester or not bot_http_session:
        return
    try:
        chat_id = current_requester["chat_id"]
        user_id = current_requester["user_id"]
        html_txt = msg_to_html(message)
        if not html_txt:
            return
        last_bridge_event_time = time.monotonic()
        mk = build_mirrored_keyboard(message, user_id) if message.buttons else None
        print(f"[RELAY -> USER {user_id}] msg_id={message.id} buttons={bool(mk)}")
        await send_formatted_msg(bot_http_session, chat_id, html_txt, mk)
    except Exception as e:
        print(f"[BRIDGE RELAY ERROR] {e}")


# ==================== MODE 1B: SMART ANTI-SPAM MULTI-GROUP POSTER ====================
async def send_with_auto_adapt(client, group: str, base_msg: str):
    """
    Pehle original message bhejta hai. Agar format/link/mention error aaye to
    automatically plain ya no-link variant try karta hai.
    """
    variants = get_message_variants(base_msg)
    last_error = None
    for v_name, v_text in variants:
        try:
            await client.send_message(group, v_text, link_preview=False)
            return True, v_name, None
        except (FloodWaitError, SlowModeWaitError, PeerFloodError, ChatWriteForbiddenError, UserBannedInChannelError):
            raise
        except Exception as e:
            last_error = e
            print(f"[ADAPT RETRY] {group} ({v_name} failed: {e}) -> trying next format...")
            await asyncio.sleep(1.5)
    return False, None, last_error


async def run_group_poster(client):
    print(f"✅ Mode 1B (Smart Anti-Spam Poster) chal raha hai — Total {len(TARGET_GROUPS)} groups...")
    peer_flood_hits = 0

    while True:
        cycle_start = time.monotonic()
        groups = list(TARGET_GROUPS)
        random.shuffle(groups)

        for group in groups:
            now_ts = time.time()
            next_ok = group_next_allowed.get(group, 0)
            if now_ts < next_ok:
                rem = int(next_ok - now_ts)
                print(f"[COOLDOWN SKIP] {group} ({rem}s baaki hain)")
                continue

            try:
                await asyncio.sleep(random.uniform(1.5, 3.5))
                ok, used_variant, err = await send_with_auto_adapt(client, group, GROUP_POST_MESSAGE)
                if ok:
                    print(f"[GROUP SENT] {group} (format: {used_variant})")
                    peer_flood_hits = 0
                else:
                    # Sabhi variants fail -> next day (24h) cooldown
                    group_next_allowed[group] = time.time() + NEXT_DAY_COOLDOWN
                    print(f"[NEXT DAY COOLDOWN] {group} (24h) — error: {err}")

                delay = random.randint(MIN_DELAY, MAX_DELAY)
                print(f"⏳ Agle group se pehle {delay}s wait...")
                await asyncio.sleep(delay)

            except FloodWaitError as e:
                wait_time = e.seconds + random.randint(10, 25)
                print(f"[FLOOD WAIT] {e.seconds}s mila, safely {wait_time}s wait kar rahe hain...")
                await asyncio.sleep(wait_time)

            except SlowModeWaitError as e:
                # Exact time limit poori hone ke baad hi post hoga (+10s buffer)
                group_next_allowed[group] = time.time() + e.seconds + 10
                print(f"[SLOW MODE] {group} mein {e.seconds}s limit hai — exact time baad post hoga.")
                await asyncio.sleep(3)

            except (ChatWriteForbiddenError, UserBannedInChannelError):
                # Permission error -> next day (24h) dubara check karega
                group_next_allowed[group] = time.time() + NEXT_DAY_COOLDOWN
                print(f"[NO PERMISSION -> 24H SKIP] {group}")
                await asyncio.sleep(3)

            except PeerFloodError:
                peer_flood_hits += 1
                cooldown = min(480 * peer_flood_hits, 3600)
                print(f"[PEER FLOOD #{peer_flood_hits}] Cooldown: {cooldown // 60} min...")
                await asyncio.sleep(cooldown)
                break

            except Exception as e:
                group_next_allowed[group] = time.time() + NEXT_DAY_COOLDOWN
                print(f"[GROUP ERROR -> 24H SKIP] {group}: {e}")
                await asyncio.sleep(5)

        elapsed = time.monotonic() - cycle_start
        jitter = random.randint(CYCLE_JITTER_MIN, CYCLE_JITTER_MAX)
        sleep_time = max(60, (CYCLE_GAP - elapsed) + jitter)
        print(f"✅ Group Cycle complete. Agla cycle {int(sleep_time)}s baad shuru hoga...")
        await asyncio.sleep(sleep_time)


# ==================== MODE 2: STOREFRONT BOT ====================
async def run_mode2_bot(client, bridge_peer):
    global bot_http_session
    await init_db()
    user_states = {}
    offset = 0
    print("✅ Mode 2 (Isolated Per-User Relay SK Store Bot) chal raha hai...")

    async with aiohttp.ClientSession() as session:
        bot_http_session = session
        await setup_bot_menu_button(session)

        while True:
            try:
                res = await tg_post(session, "getUpdates", {"offset": offset, "timeout": 25})
                for upd in res.get("result", []):
                    offset = upd["update_id"] + 1

                    if "message" in upd:
                        msg = upd["message"]
                        chat_id = msg["chat"]["id"]
                        user_id = msg["from"]["id"]
                        text = msg.get("text", "").strip()
                        print(f"[USER MSG] {user_id}: {text}")

                        if text in ("/start", "/menu", "🚀 Start Menu"):
                            user_states.pop(user_id, None)
                            if await is_user_joined(session, user_id):
                                await send_start_reply_keyboard(session, chat_id)
                                asyncio.create_task(run_bridge_action(
                                    user_id, chat_id,
                                    lambda: client.send_message(bridge_peer, "/start")
                                ))
                            else:
                                await send_force_join_prompt(session, chat_id)

                        elif user_id in user_states and user_states[user_id]["step"] == "awaiting_amount":
                            try:
                                amount = float(text)
                                if amount <= 0:
                                    raise ValueError
                            except ValueError:
                                await send_formatted_msg(session, chat_id, "❌ Valid amount daalein (example: <code>10.50</code>).")
                                continue

                            method = user_states.pop(user_id)["method"]
                            order_id = uuid.uuid4().hex[:10]
                            async with aiosqlite.connect(DB_FILE) as db:
                                await db.execute(
                                    "INSERT INTO deposits (order_id, user_id, method, amount, status) VALUES (?, ?, ?, ?, ?)",
                                    (order_id, user_id, method, amount, "pending"),
                                )
                                await db.commit()

                            if method == "binance":
                                await send_formatted_msg(
                                    session,
                                    chat_id,
                                    f"🔶 <b>Binance Pay Deposit</b>\n\n"
                                    f"Amount: <b>{amount:.2f} USDT</b>\n"
                                    f"Binance User ID: <code>{BINANCE_PAY_ID}</code>\n"
                                    f"Order ID: <code>{order_id}</code>",
                                    {
                                        "inline_keyboard": [
                                            [color_btn("🔄 Check Status", callback_data=f"chk_{order_id}", style="success")],
                                            [color_btn("⬅️ Back to Menu", callback_data="back_menu", style="primary")],
                                        ]
                                    },
                                )
                            else:
                                exact_amt = f"{amount + 0.0009:.4f}"
                                qr_bytes = generate_qr(USDT_BEP20_ADDRESS)
                                caption = (
                                    f"💎 <b>USDT BEP20 — AUTO DEPOSIT</b>\n\n"
                                    f"Order: <code>{order_id}</code>\n"
                                    f"Transfer EXACTLY: <b>{exact_amt} USDT</b>\n"
                                    f"Address: <code>{USDT_BEP20_ADDRESS}</code>"
                                )
                                markup = {
                                    "inline_keyboard": [
                                        [color_btn("🔄 Check Status", callback_data=f"chk_{order_id}", style="success")],
                                        [color_btn("⬅️ Back to Menu", callback_data="back_menu", style="primary")],
                                    ]
                                }
                                await send_photo_bytes(session, chat_id, qr_bytes, caption, markup)

                        else:
                            if await is_user_joined(session, user_id):
                                asyncio.create_task(run_bridge_action(
                                    user_id, chat_id,
                                    lambda t=text: client.send_message(bridge_peer, t)
                                ))

                    elif "callback_query" in upd:
                        cb = upd["callback_query"]
                        data = cb["data"]
                        chat_id = cb["message"]["chat"]["id"]
                        user_id = cb["from"]["id"]

                        if data == "verify_join":
                            if await is_user_joined(session, user_id):
                                await tg_post(session, "answerCallbackQuery", {
                                    "callback_query_id": cb["id"],
                                    "text": "✅ Verification successful!",
                                })
                                await send_start_reply_keyboard(session, chat_id)
                                asyncio.create_task(run_bridge_action(
                                    user_id, chat_id,
                                    lambda: client.send_message(bridge_peer, "/start")
                                ))
                            else:
                                await tg_post(session, "answerCallbackQuery", {
                                    "callback_query_id": cb["id"],
                                    "text": "❌ Aapne abhi channel join nahi kiya hai!",
                                    "show_alert": True,
                                })
                            continue

                        await tg_post(session, "answerCallbackQuery", {"callback_query_id": cb["id"]})

                        if not await is_user_joined(session, user_id):
                            await send_force_join_prompt(session, chat_id)
                            continue

                        if data == "back_menu":
                            asyncio.create_task(run_bridge_action(
                                user_id, chat_id,
                                lambda: client.send_message(bridge_peer, "/start")
                            ))

                        elif data.startswith("br_"):
                            _, msg_id_str, r_str, c_str = data.split("_")
                            b_msg_id = int(msg_id_str)
                            r_idx, c_idx = int(r_str), int(c_str)

                            async def _do_click(uid=user_id, mid=b_msg_id, r=r_idx, c=c_idx):
                                target_msg = bridge_msg_map.get((uid, mid))
                                if not target_msg:
                                    target_msg = await client.get_messages(bridge_peer, ids=mid)
                                if target_msg and target_msg.buttons:
                                    await target_msg.click(r, c)
                                else:
                                    await client.send_message(bridge_peer, "/start")

                            asyncio.create_task(run_bridge_action(user_id, chat_id, _do_click))

                        elif data == "wallet_topup":
                            markup = {
                                "inline_keyboard": [
                                    [color_btn("🔶 Binance Pay (USDT)", callback_data="pay_binance", style="primary")],
                                    [color_btn("🟢 USDT BEP20", callback_data="pay_bep20", style="success")],
                                    [color_btn("⬅️ Back to Menu", callback_data="back_menu", style="danger")],
                                ]
                            }
                            await send_formatted_msg(session, chat_id, "💵 <b>Top Up Wallet</b>\n\nPayment method choose karein:", markup)

                        elif data in ("pay_binance", "pay_bep20"):
                            user_states[user_id] = {"step": "awaiting_amount", "method": data.replace("pay_", "")}
                            await send_formatted_msg(session, chat_id, "💰 Deposit amount enter karein (example: <code>5.00</code>):")

                        elif data.startswith("chk_"):
                            order_id = data.replace("chk_", "")
                            await send_formatted_msg(
                                session,
                                chat_id,
                                f"⏳ <b>Deposit:</b> <code>{order_id}</code>\n"
                                f"Status: <b>Pending verification</b>\n"
                                f"Manual confirmation ke liye {SUPPORT_USERNAME} par screenshot bhejein.",
                            )

                        elif data == "history":
                            await send_formatted_msg(session, chat_id, "📦 <b>Purchase History</b>\n\nAbhi koi completed order nahi hai.")

            except Exception as e:
                print(f"[BOT ERROR] {e}")
                await asyncio.sleep(3)


# ==================== MAIN ====================
async def main():
    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
    await client.start()

    bridge_peer = await client.get_entity(BRIDGE_BOT_USERNAME)
    print(f"✅ Bridge Bot Resolved: {bridge_peer.id} (@{BRIDGE_BOT_USERNAME})")

    # Mode 1A: Source (@nanipremiumglobal) -> Target (@Mod_appsse)
    @client.on(events.NewMessage(chats=SOURCE_CHANNEL))
    async def mode1a_handler(event):
        try:
            text = msg_to_html(event.message)
            markup = {"inline_keyboard": [[color_btn("🛒 Click to Buy Now", url=BOT_LINK, style="success")]]}
            if bot_http_session:
                if event.message.media:
                    photo_bytes = await event.message.download_media(bytes)
                    if photo_bytes:
                        await send_photo_bytes(bot_http_session, f"@{TARGET_CHANNEL}", photo_bytes, text, markup)
                    else:
                        await send_formatted_msg(bot_http_session, f"@{TARGET_CHANNEL}", text, markup)
                else:
                    await send_formatted_msg(bot_http_session, f"@{TARGET_CHANNEL}", text, markup)
                print(f"[MODE 1A POSTED] Msg ID: {event.message.id}")
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 10)
        except Exception as e:
            print(f"[MODE 1A ERROR] {e}")

    # Bridge Listener
    @client.on(events.NewMessage(chats=bridge_peer))
    async def on_bridge_new(event):
        if not event.out:
            await relay_bridge_message(event.message)

    @client.on(events.MessageEdited(chats=bridge_peer))
    async def on_bridge_edit(event):
        if not event.out:
            await relay_bridge_message(event.message)

    await asyncio.gather(
        run_mode2_bot(client, bridge_peer),
        run_group_poster(client),
        client.run_until_disconnected(),
    )


if __name__ == "__main__":
    asyncio.run(main())
