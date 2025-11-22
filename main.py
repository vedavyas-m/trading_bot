import time
import random
import colorama
from datetime import datetime, time as dtime
from colorama import Fore, Style

# --- LOCAL MODULES ---
from network_client import NetworkClient
from decision_engine import DecisionEngine
from holiday_manager import HolidayManager
from logger import log_setup
from notification_manager import send_telegram_alert
from config import MIN_WAIT, MAX_WAIT

colorama.init(autoreset=True)

# --- STATEFUL SIGNAL MANAGER ---
class SignalManager:
    def __init__(self):
        self.active_signals = {}  
        self.alert_history = {}   
        self.COOLDOWN_MINUTES = 15

    def process_signals(self, incoming_signals):
        current_map = {f"{t['Action']}_{t['Strike']}": t for t in incoming_signals}
        active_ids = set(self.active_signals.keys())
        current_ids = set(current_map.keys())

        # 1. CONDITIONS LOST
        for sig_id in active_ids - current_ids:
            old_trade = self.active_signals[sig_id]
            print(f"{Fore.MAGENTA}>>> CONDITIONS NOT MET: {old_trade['Action']} {old_trade['Strike']}{Style.RESET_ALL}")
            log_setup({**old_trade, 'Action': "CONDITIONS FAILED ⚠️", 'Logic': "Signal removed."})
            del self.active_signals[sig_id]

        # 2. NEW SIGNALS
        for sig_id in current_ids - active_ids:
            trade = current_map[sig_id]
            self._trigger_alert(trade)
            self.active_signals[sig_id] = trade

        # 3. PERSISTENT SIGNALS
        for sig_id in current_ids.intersection(active_ids):
            self.active_signals[sig_id] = current_map[sig_id] 

    def _trigger_alert(self, trade):
        # Check history to prevent spamming the same signal repeatedly
        sig_id = f"{trade['Action']}_{trade['Strike']}"
        last_time = self.alert_history.get(sig_id)
        
        if last_time:
            elapsed = (datetime.now() - last_time).total_seconds() / 60
            if elapsed < self.COOLDOWN_MINUTES:
                print(f"{Fore.YELLOW}>>> Signal Return (Silent): {trade['Strike']}{Style.RESET_ALL}")
                return

        self.alert_history[sig_id] = datetime.now()
        
        # Alert
        action_color = Fore.GREEN if "CALL" in trade['Action'] else Fore.RED
        print(f"{Fore.GREEN}>>> FRESH SIGNAL DETECTED! <<<{Style.RESET_ALL}")
        print(f"{action_color}{trade['Action']} {trade['Strike']} ({trade['Expiry']}) @ {trade['LTP']}{Style.RESET_ALL}")
        print(f"Logic: {trade['Logic']} | Type: {trade['Type']}")
        
        log_setup(trade)
        send_telegram_alert(trade)
        print(f"{Fore.CYAN}(Alert Sent. Tracking...){Style.RESET_ALL}")

# --- MAIN LOOP ---
def is_market_open(holiday_mgr):
    now = datetime.now()
    if now.weekday() > 4: return False, "Weekend"
    if holiday_mgr.is_today_holiday(): return False, "NSE Holiday"
    
    current_time = now.time()
    if dtime(9, 15) <= current_time <= dtime(15, 30): return True, "Market Open"
    return False, "Off-Hours"

def main():
    print(f"{Fore.YELLOW}================================================={Style.RESET_ALL}")
    print(f"{Fore.YELLOW}       NSE SIGNAL SCANNER (Live)                 {Style.RESET_ALL}")
    print(f"{Fore.CYAN}   Logs: 'data/' | Strategy: Trend + Scalp       {Style.RESET_ALL}")
    print(f"{Fore.YELLOW}================================================={Style.RESET_ALL}")
    
    client = NetworkClient()
    engine = DecisionEngine()
    holiday_mgr = HolidayManager()
    manager = SignalManager()

    while True:
        try:
            market_status, reason = is_market_open(holiday_mgr)
            
            if not market_status:
                now_str = datetime.now().strftime('%H:%M:%S')
                if reason in ["Weekend", "NSE Holiday"]:
                    print(f"[{now_str}] Market Closed ({reason}). Hibernating 1 hr...")
                    time.sleep(3600)
                else:
                    print(f"[{now_str}] Market Closed ({reason}). Sleeping 60s...")
                    time.sleep(60)
                continue

            print(f"Scanning market... [{datetime.now().strftime('%H:%M:%S')}]", end='\r')
            chain_data, spurts_data = client.fetch_data()

            if chain_data and spurts_data:
                raw_signals = engine.analyze(chain_data, spurts_data)
                if raw_signals or manager.active_signals:
                    print() # Newline to keep output clean
                    manager.process_signals(raw_signals)
            else:
                print(f"\n{Fore.RED}(!) Data fetch error.{Style.RESET_ALL}")

            time.sleep(random.randint(MIN_WAIT, MAX_WAIT))

        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}Scanner stopped.{Style.RESET_ALL}")
            break
        except Exception as e:
            print(f"{Fore.RED}ERROR: {e}{Style.RESET_ALL}")
            time.sleep(30)

if __name__ == "__main__":
    main()