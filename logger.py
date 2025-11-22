import os
from datetime import datetime

def log_setup(trade_data):
    """Logs the detected setup to a daily text file."""
    
    # 1. Create Filename based on Today's Date
    today_date = datetime.now().strftime("%Y-%m-%d")
    directory = "data"
    filepath = os.path.join(directory, f"setups_{today_date}.txt")
    
    # 2. Ensure 'data' folder exists
    if not os.path.exists(directory):
        os.makedirs(directory)
        
    # 3. Format the Log Entry
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    log_entry = (
        f"--------------------------------------------------\n"
        f"TIME:   {timestamp}\n"
        f"SIGNAL: {trade_data['Action']}\n"
        f"STRIKE: {trade_data['Strike']} ({trade_data['Type']})\n"
        f"PRICE:  {trade_data['LTP']}\n"
        f"LOGIC:  {trade_data['Logic']}\n"
        f"--------------------------------------------------\n\n"
    )
    
    # 4. Append to File
    try:
        with open(filepath, "a", encoding='utf-8') as f:
            f.write(log_entry)
        print(f"   [JOURNAL] Setup saved to {filepath}")
    except Exception as e:
        print(f"   (!) Failed to log trade: {e}")