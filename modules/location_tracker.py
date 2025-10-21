# modules/location_tracker.py
import requests
from config import config

class LocationTracker:
    def __init__(self):
        self.backend_url = "http://localhost:8000"
    
    async def share_current_location(self, driver_name: str, lat: float = None, lng: float = None):
        """Share driver location with backend"""
        try:
            if lat is None or lng is None:
                # Use depot location as fallback
                lat = config.DEPOT_LOCATION[0]
                lng = config.DEPOT_LOCATION[1]
            
            location_data = {
                "driver_id": f"driver_{driver_name}",
                "driver_name": driver_name,
                "lat": lat,
                "lng": lng,
                "status": "active"
            }
            
            response = requests.post(f"{self.backend_url}/api/location", json=location_data)
            return response.status_code == 200
            
        except Exception as e:
            print(f"Location sharing error: {e}")
            return False

location_tracker = LocationTracker()