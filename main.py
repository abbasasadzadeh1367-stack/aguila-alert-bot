import asyncio
import json
import os
import urllib.request
import websockets
from datetime import datetime

WALLET = "0x1f250Df59A777d61Cb8bd043c12970F3AFE4F925"
WS_URL = "wss://api.hyperliquid.xyz/ws"

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": CHAT_ID,
        "text": message
    }).encode("utf-8")

    request = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        response.read()


def process_fill(fill):
    coin = fill.get("coin", "?")
    side = fill.get("side", "")
    price = fill.get("px", "?")
    size = fill.get("sz", "?")

    try:
        old = float(fill["startPosition"])
        amount = float(size)
        new = old + amount if side == "B" else old - amount

        if old == 0 and new != 0:
            action = "باز کردن پوزیشن"
        elif old * new < 0:
            action = "بستن پوزیشن قبلی و باز کردن پوزیشن مخالف"
        elif abs(new) > abs(old):
            action = "افزایش پوزیشن"
        else:
            action = "کاهش یا بستن پوزیشن"

        direction = "LONG" if new > 0 else "SHORT"

    except (KeyError, ValueError, TypeError):
        action = "ثبت معامله"
        direction = "نامشخص"

    timestamp = datetime.now().strftime("%H:%M:%S")

    message = (
        f"🔔 هشدار AguilaTrades\n\n"
        f"📌 ارز: {coin}\n"
        f"📊 وضعیت: {action}\n"
        f"جهت: {direction}\n"
        f"💰 قیمت: {price}\n"
        f"📦 حجم معامله: {size}\n"
        f"🕒 زمان دریافت: {timestamp}"
    )

    return message


async def main():
    while True:
        try:
            async with websockets.connect(
                WS_URL,
                ping_interval=20,
                ping_timeout=20
            ) as ws:

                await ws.send(json.dumps({
                    "method": "subscribe",
                    "subscription": {
                        "type": "userFills",
                        "user": WALLET
                    }
                }))

                print("Connected to Hyperliquid")

                async for raw in ws:
                    event = json.loads(raw)

                    if event.get("channel") != "userFills":
                        continue

                    data = event.get("data", {})

                    if data.get("isSnapshot"):
                        continue

                    for fill in data.get("fills", []):
                        message = process_fill(fill)
                        await asyncio.to_thread(
                            send_telegram, message
                        )

        except Exception as error:
            print("Connection error:", error)
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
