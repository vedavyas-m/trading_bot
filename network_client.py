import requests
import time
from config import HEADERS, URL_CHAIN, URL_SPURTS, URL_HOLIDAYS

class NetworkClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def fetch_data(self):
        """Fetches both Option Chain and OI Spurts in one go."""
        try:
            # 1. Fetch Option Chain
            r_chain = self.session.get(URL_CHAIN, timeout=10)
            if r_chain.status_code != 200:
                print(f"(!) Error fetching Chain: {r_chain.status_code}")
                return None, None
            
            # Small sleep to behave like a human
            time.sleep(1) 

            # 2. Fetch OI Spurts
            r_spurts = self.session.get(URL_SPURTS, timeout=10)
            if r_spurts.status_code != 200:
                print(f"(!) Error fetching Spurts: {r_spurts.status_code}")
                return None, None

            return r_chain.json(), r_spurts.json()

        except Exception as e:
            print(f"(!) Network Exception (fetch_data): {e}")
            return None, None

    def fetch_holidays(self):
        """Fetches the official trading holiday list."""
        try:
            response = self.session.get(URL_HOLIDAYS, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"(!) Failed to fetch holidays: {response.status_code}")
                return None
        except Exception as e:
            print(f"(!) Holiday Fetch Error: {e}")
            return None