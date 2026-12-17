
import os
import asyncio
import yfinance as yf
import pandas as pd

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
CHATS = set()
LAST_SIGNAL = None


def analyze_gold():
    df = yf.Ticker("XAUUSD=X").history(
        period="2d", interval="5m"
    )

    if df.empty or len(df) < 30:
        return "اطلاعات کافی از بازار طلا دریافت نشد."

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))

    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)

    atr = tr.rolling(14).mean().iloc[-1]

    price = float(close.iloc[-1])
    e9 = float(ema9.iloc[-1])
    e21 = float(ema21.iloc[-1])
    r = float(rsi.iloc[-1])

    if e9 > e21 and 52 <= r <= 68:
        side = "BUY 🟢"
        stop = price - 1.5 * atr
        target = price + 3 * atr
    elif e9 < e21 and 32 <= r <= 48:
        side = "SELL 🔴"
        stop = price + 1.5 * atr
        target = price - 3 * atr
    else:
        return (
            f"🥇 تحلیل XAUUSD\n"
            f"قیمت: {price:.2f}\n"
            f"RSI: {r:.1f}\n"
            f"EMA 9: {e9:.2f}\n"
            f"EMA 21: {e21:.2f}\n\n"
            "⏳ فعلاً سیگنال معتبر نداریم."
        )

    return (
        f"🥇 سیگنال XAUUSD\n\n"
        f"جهت: {side}\n"
        f"ورود: {price:.2f}\n"
        f"حد ضرر: {stop:.2f}\n"
        f"حد سود: {target:.2f}\n\n"
        f"RSI: {r:.1f}\n"
        f"بازه تحلیل: 5 دقیقه\n"
        "⚠️ سیگنال آزمایشی و غیرقطعی است."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    CHATS.add(update.effective_chat.id)
    await update.message.reply_text(
        "سلام! 🤖 ربات تحلیل‌گر طلا فعال شد.\n\n"
        "/analyze - تحلیل فوری طلا\n"
        "/start - فعال‌سازی دریافت سیگنال خودکار\n\n"
        "بررسی بازار هر ۵ دقیقه انجام می‌شود."
    )


async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("در حال بررسی بازار طلا...")
    result = await asyncio.to_thread(analyze_gold)
    await update.message.reply_text(result)


async def automatic_scan(context: ContextTypes.DEFAULT_TYPE):
    global LAST_SIGNAL

    result = await asyncio.to_thread(analyze_gold)

    if "سیگنال XAUUSD" not in result:
        return

    if result == LAST_SIGNAL:
        return

    LAST_SIGNAL = result

    for chat_id in list(CHATS):
        try:
            await context.bot.send_message(
                chat_id=chat_id,
                text=result
            )
        except Exception as e:
            print("Telegram error:", e)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("analyze", analyze))

    app.job_queue.run_repeating(
        automatic_scan,
        interval=300,
        first=30
    )

    print("AI Eternal Gold Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
