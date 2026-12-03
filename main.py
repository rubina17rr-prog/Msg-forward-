import os
import time
import asyncio
import random
from threading import Thread
from telethon import TelegramClient, errors
from telethon.sessions import StringSession

try:
    from flask import Flask
    FLASK_INSTALLED = True
except ImportError:
    FLASK_INSTALLED = False

# ================= CONFIGURATION =================
# Environment variable set ho to uska use hoga, warna niche di gayi value use hogi
API_ID = int(os.environ.get("API_ID", "32922341"))
API_HASH = os.environ.get("API_HASH", "c22e8a72384629d148249a3e501ded82")
SESSION_STRING = os.environ.get(
    "SESSION_STRING",
    "1BVtsOHQBuxSrdK_csAcOZtb8yhl0RrrnHHCo4Z73uvxgNyEV7kFg7LjW9XxuXIbfOJYgHZe8_jAm5-fFZv01dx59JENNB5a0fEBH2ZvORGcYsgfrCRVX_A3NIZAfVzH33TWRMPMIWEaZJOjcySYJLOLy9fqd7BUYts28gTh-V5JtQrq_6GxCdUsszbFDmmkZ9PULrGOzMEzeHgYf_PrjQXgXgy92-rgCJ1hzwiQYxyn0HAviHkkw86h_qOEAldRRUy-7dqs5U_XxJosY5-V3YU4Ybfg9BcOV5m5ykgAhJtykjCC_lYhm0Wn-qNMFnUiYa2fzwD_lRLqGF4u-cdpRVXhC9vDaJAU=",
)

# Source Channels aur Message IDs
SOURCES = {
    "@cjjg7": [15],
    "@jgitih": [2],
}

# Target Groups (13 purane + 18 naye = 31 total)
TARGET_GROUPS = [
    # Purane 13 groups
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

# Time Settings
CYCLE_SECONDS = 90 * 60           # Har 90 minutes mein naya round
DELAY_BETWEEN_GROUPS = (45, 75)   # Har target ke beech random gap (seconds)
DROP_AUTHOR_TAG = False
# =================================================


def keep_alive():
    if not FLASK_INSTALLED:
        return

    app = Flask(__name__)

    @app.route("/")
    def home():
        return "✅ Multi-Channel Auto Forwarder is Running!"

    def run_flask():
        port = int(os.environ.get("PORT", 8080))
        app.run(host="0.0.0.0", port=port)

    t = Thread(target=run_flask, daemon=True)
    t.start()
    print("🌐 Flask Keep-Alive Server Started!")


client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


async def ensure_connected():
    if not client.is_connected():
        await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError("Session authorized nahi hai. Nayi SESSION_STRING banayein.")


async def start_forwarding():
    await client.start()
    print("✅ Userbot successfully login ho gaya hai!")

    round_count = 1
    while True:
        round_start = time.monotonic()
        print(f"\n🔄 --- Forwarding Round {round_count} Shuru (Total targets: {len(TARGET_GROUPS)}) ---")

        for source_channel, msg_ids in SOURCES.items():
            for msg_id in msg_ids:
                print(f"\n📨 Source [{source_channel}] | Message ID [{msg_id}]")

                for group in TARGET_GROUPS:
                    try:
                        await ensure_connected()
                        await client.forward_messages(
                            entity=group,
                            messages=msg_id,
                            from_peer=source_channel,
                            drop_author=DROP_AUTHOR_TAG,
                        )
                        print(f"  ✔️ Sent to {group}")

                        delay = random.randint(*DELAY_BETWEEN_GROUPS)
                        await asyncio.sleep(delay)

                    except errors.FloodWaitError as e:
                        wait_time = e.seconds + 10
                        print(f"  ⚠️ FloodWait in {group}: {wait_time}s rukna padega...")
                        await asyncio.sleep(wait_time)

                    except errors.SlowModeWaitError as e:
                        print(f"  ⏳ SlowMode in {group}: {e.seconds}s baaki hain (Skip)...")
                        await asyncio.sleep(random.randint(5, 10))

                    except errors.ChatWriteForbiddenError:
                        print(f"  ❌ {group} mein likhne/bhejne ki permission nahi hai (Skip).")
                        await asyncio.sleep(random.randint(3, 6))

                    except errors.ChannelPrivateError:
                        print(f"  🔒 {group} private ya inaccessible hai (Skip).")
                        await asyncio.sleep(random.randint(3, 6))

                    except Exception as e:
                        print(f"  ❌ Error in {group}: {type(e).__name__}: {e}")
                        await asyncio.sleep(random.randint(5, 10))

        elapsed = time.monotonic() - round_start
        remaining = max(0.0, CYCLE_SECONDS - elapsed)
        print(
            f"\n✅ Round {round_count} Complete ({elapsed / 60:.1f} min lage)! "
            f"Agle round ke liye {remaining / 60:.1f} min ka wait..."
        )
        round_count += 1
        await asyncio.sleep(remaining)


async def main():
    async with client:
        await start_forwarding()


if __name__ == "__main__":
    keep_alive()
    asyncio.run(main())
