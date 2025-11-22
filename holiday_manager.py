import os
import json
from datetime import datetime
from network_client import NetworkClient

class HolidayManager:
    def __init__(self):
        self.filename = "data/holidays.json"
        self.client = NetworkClient()
        self.holidays = []
        # Load immediately on startup
        self._ensure_fresh_data()

    def _ensure_fresh_data(self):
        """
        Ensures we have a holiday list downloaded TODAY.
        If the file is old or missing, it fetches from NSE.
        """
        today = datetime.now().date()
        file_is_fresh = False

        # 1. Check if local file exists and is from today
        if os.path.exists(self.filename):
            file_timestamp = os.path.getmtime(self.filename)
            file_date = datetime.fromtimestamp(file_timestamp).date()
            if file_date == today:
                file_is_fresh = True

        # 2. Fetch if not fresh
        if not file_is_fresh:
            print(f"   [HOLIDAY] Local file is old or missing. Fetching from NSE...")
            self._fetch_and_save()
        
        # 3. Load into memory
        self._load_from_file()

    def _fetch_and_save(self):
        """Connects to NSE API and saves the 'FO' holiday list."""
        try:
            data = self.client.fetch_holidays()
            
            if data and 'FO' in data:
                # Extract only the dates from the FO segment
                # format in JSON: "26-Jan-2025"
                holiday_list = [h['tradingDate'] for h in data['FO']]
                
                # Ensure directory exists
                if not os.path.exists("data"):
                    os.makedirs("data")
                
                # Save to JSON
                with open(self.filename, 'w') as f:
                    json.dump(holiday_list, f)
                
                print(f"   [HOLIDAY] Updated successfully. {len(holiday_list)} holidays found.")
            else:
                print("   (!) Error: Could not find 'FO' segment in holiday data.")
        
        except Exception as e:
            print(f"   (!) Failed to fetch holidays: {e}")

    def _load_from_file(self):
        """Loads the JSON file into the self.holidays list."""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    self.holidays = json.load(f)
            except:
                self.holidays = []

    def is_today_holiday(self):
        """
        Checks if today is a holiday.
        Also triggers a data refresh if we rolled over to a new day.
        """
        # 1. Refresh data if we are in a new day (e.g., bot ran overnight)
        self._ensure_fresh_data()

        # 2. Check today's date against the list
        today_str = datetime.now().strftime("%d-%b-%Y") # Matches "26-Jan-2025"
        
        if today_str in self.holidays:
            print(f"   [HOLIDAY ALERT] Market is CLOSED today ({today_str}).")
            return True
        
        return False