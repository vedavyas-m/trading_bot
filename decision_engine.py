import pandas as pd
from datetime import datetime
from py_vollib.black_scholes.greeks.analytical import delta, gamma
from config import PCR_BULLISH, PCR_BEARISH, RISK_FREE_RATE

class DecisionEngine:
    def __init__(self):
        self.spot_price = 0

    def _calculate_greeks(self, option_type, strike, expiry_str, iv):
        """
        Calculates Black-Scholes Delta and Gamma.
        """
        try:
            # 1. Calculate Time to Expiry (in Years)
            expiry_date = datetime.strptime(expiry_str, "%d-%b-%Y")
            today = datetime.now()
            
            # Difference in days + seconds fraction
            diff = expiry_date - today
            days_to_expiry = diff.days + (diff.seconds / 86400)
            
            # Avoid division by zero for 0DTE (set minimum 1 minute)
            time_years = max(days_to_expiry / 365.0, 0.0001)
            
            # 2. Prepare Inputs
            # py_vollib expects: flag ('c'/'p'), S, K, t, r, sigma
            flag = 'c' if option_type == "CE" else 'p'
            sigma = iv / 100.0  # Convert IV from 25.5 to 0.255
            
            if sigma == 0: return 0, 0 # Cannot calc if IV is missing

            # 3. Calculate
            d = delta(flag, self.spot_price, strike, time_years, RISK_FREE_RATE, sigma)
            g = gamma(flag, self.spot_price, strike, time_years, RISK_FREE_RATE, sigma)
            
            return round(d, 2), round(g, 4)

        except Exception:
            return 0, 0

    def analyze(self, chain_json, spurts_json):
        if not chain_json or not spurts_json:
            return []

        try:
            records = chain_json['records']
            self.spot_price = records['underlyingValue']
            timestamp = records['timestamp']
            
            # TARGET: ONLY NEAREST EXPIRY (Maximum Liquidity)
            target_expiry = records['expiryDates'][0]
            
            # Global PCR
            tot_ce_oi = records['CE']['totOI']
            tot_pe_oi = records['PE']['totOI']
            pcr = round(tot_pe_oi / tot_ce_oi, 2)
            
        except KeyError:
            return []

        print(f"\n[{timestamp}] NIFTY: {self.spot_price} | PCR: {pcr}")

        signals = []
        
        # Categories: Trend vs Scalp
        targets = [
            {"key": "Rise-in-OI-Rise",  "label": "TREND (Long Buildup)", "desc": "Fresh Buyers"},
            {"key": "Slide-in-OI-Rise", "label": "SCALP (Short Covering)", "desc": "Writers Panic"}
        ]

        for target in targets:
            category_key = target["key"]
            label = target["label"]
            
            items_list = []
            for group in spurts_json['data']:
                if category_key in group:
                    items_list = group[category_key]
                    break
            
            if not items_list: continue

            for item in items_list:
                # 1. Filter NIFTY Index Options Only
                if item.get('symbol') != 'NIFTY' or item.get('instrument') != 'Index Options':
                    continue
                
                # 2. Filter Current Expiry Only
                if item.get('expiryDate') != target_expiry:
                    continue

                # 3. Extract Details
                try:
                    identifier = item.get('identifier', '')
                    if "PE" in identifier: option_type = "PE"
                    elif "CE" in identifier: option_type = "CE"
                    else: continue
                    
                    strike = item.get('strikePrice', 0)
                    if strike == 0: 
                         strike = float(identifier.split(option_type)[-1].replace('.00',''))
                except: continue

                # --- 4. FETCH IV FROM CHAIN DATA ---
                # Spurts data usually doesn't have IV, so we look it up in the Chain data
                iv = 0
                try:
                    for c_item in chain_json['records']['data']:
                        if c_item['strikePrice'] == strike and c_item['expiryDates'] == target_expiry:
                            if option_type in c_item:
                                iv = c_item[option_type]['impliedVolatility']
                            break
                except: pass

                # --- 5. CALCULATE GREEKS ---
                trade_delta, trade_gamma = self._calculate_greeks(option_type, strike, target_expiry, iv)

                # FILTER: Ignore Deep OTM (<0.3) and Deep ITM (>0.75)
                if abs(trade_delta) < 0.30 or abs(trade_delta) > 0.75:
                    continue

                # --- 6. ENTRY RULES ---
                
                # BUY CALL
                if pcr >= PCR_BULLISH and option_type == "CE":
                    signals.append({
                        "Action": "BUY CALL 🟢",
                        "Type": label,
                        "Strike": strike,
                        "Expiry": item['expiryDate'],
                        "LTP": item['ltp'],
                        "Logic": f"PCR {pcr} | Delta {trade_delta} | Gamma {trade_gamma}"
                    })

                # BUY PUT
                elif pcr <= PCR_BEARISH and option_type == "PE":
                    signals.append({
                        "Action": "BUY PUT 🔴",
                        "Type": label,
                        "Strike": strike,
                        "Expiry": item['expiryDate'],
                        "LTP": item['ltp'],
                        "Logic": f"PCR {pcr} | Delta {trade_delta} | Gamma {trade_gamma}"
                    })
        
        return signals