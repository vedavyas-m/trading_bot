import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

def send_telegram_alert(trade_data):
    """Sends a formatted trade alert to Telegram."""
    
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("   (!) Telegram credentials missing. Skipping alert.")
        return

    # Format the message with HTML for bold/italics
    emoji = "🟢" if "CALL" in trade_data['Action'] else "🔴"
    
    message = (
        f"{emoji} <b>ENTRY SIGNAL DETECTED</b> {emoji}\n\n"
        f"<b>Action:</b> {trade_data['Action']}\n"
        f"<b>Strike:</b> {trade_data['Strike']} ({trade_data['Expiry']})\n"
        f"<b>Price:</b> ₹{trade_data['LTP']}\n"
        f"<b>Type:</b> {trade_data['Type']}\n\n"
        f"🔍 <i>Logic: {trade_data['Logic']}</i>"
    )
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        requests.post(url, json=payload, timeout=5)
        print("   >>> 📨 Telegram Alert Sent!")
    except Exception as e:
        print(f"   (!) Failed to send Telegram alert: {e}")