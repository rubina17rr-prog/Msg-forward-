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
# Behtar hai ki inhe environment variables mein set karein
API_ID = int(os.environ.get("API_ID", "32922341"))
API_HASH = os.environ.get("API_HASH", "c22e8a72384629d148249a3e501ded82")
SESSION_STRING = os.environ.get(
    "SESSION_STRING",
    "1BVtsOMUBu0zIbRmCKsQk-VJiaWFeBXYZDytrwnI7ts9_W8h945E41_OqdA2zSHmCluxy6A7fSm5VeeBO464RmiIDQkdyrEMQnsYnrg_FPMvmrh4lQV-LLPxndnFk6ZM3hWAgPY5O2hOs3PlYrqqRg_gXyJ6bjTtduXJd_-v1BiC7v6nRMur2hS0y5GA7HmMsCMHihcbSrZ0NTQGAn-W-TiaAkz8GQ-RxxWWMGFfdTlfwnszfaDPrWU4peYYbh4kpjJChHMD_JdPvAZSylx3psd2LThBVSfXPi-4sPmhDmOpG1voePRN9rL1UoMJ1Z7kcaEhv5veeTeellpKNbBrb3eeKMek1-6A="
)

# Source Channels aur Message IDs
SOURCES = {
    "@cjjg7": [15],
    "@jgitih": [2],
}

# Updated Target Groups (13 groups)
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
]

# Time Settings
CYCLE_SECONDS = 50 * 60          # Har 50 minutes (3000s) mein round start hoga
DELAY_BETWEEN_GROUPS = (35, 50)  # Har group ke beech random gap (seconds)

DROP_AUTHOR_TAG = False
# =================================================


def keep_alive():
    if not FLASK_INSTALLED:
        return

    app = Flask(__name__)

    @app.route("/")
    def home():
        return "✅ TG SHOP Multi-Channel Auto Forwarder is Running 24/7!"

    def run_flask():
        port = int(os.environ.get("PORT", 8080))
        app.run(host="0.0.0.0", port=port)

    t = Thread(target=run_flask, daemon=True)
    t.start()
    print("🌐 Flask Keep-Alive Server Started!")


client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


async def start_forwarding():
    await client.start()
    print("✅ Userbot successfully login ho gaya hai!")

    round_count = 1
    while True:
        round_start = time.monotonic()
        print(f"\n🔄 --- Forwarding Round {round_count} Shuru ---")

        for source_channel, msg_ids in SOURCES.items():
            for msg_id in msg_ids:
                print(f"\n📨 Channel [{source_channel}] ka Message ID [{msg_id}] bhej rahe hain...")

                for group in TARGET_GROUPS:
                    try:
                        await client.forward_messages(
                            entity=group,
                            messages=msg_id,
                            from_peer=source_channel,
                            drop_author=DROP_AUTHOR_TAG,
                        )
                        print(f"  ✔️ Sent to {group}")

                        sleep_time = random.randint(*DELAY_BETWEEN_GROUPS)
                        await asyncio.sleep(sleep_time)

                    except errors.FloodWaitError as e:
                        print(f"  ⚠️ FloodWait: {e.seconds} seconds rukna padega...")
                        await asyncio.sleep(e.seconds + 5)
                    except errors.SlowModeWaitError as e:
                        print(f"  ⏳ SlowMode in {group}: {e.seconds}s baad hi bhej sakte hain (Skipping)...")
                    except errors.ChatWriteForbiddenError:
                        print(f"  ❌ Error: {group} mein message bhejne ki permission nahi hai.")
                    except Exception as e:
                        print(f"  ❌ Error in {group}: {e}")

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
