# modules/delivery_status.py
import requests

class DeliveryStatusManager:
    def __init__(self):
        self.backend_url = "http://localhost:8000"
    
    async def update_status(self, order_id: str, status: str, driver_id: str, notes: str = ""):
        """Update delivery status"""
        try:
            status_data = {
                "order_id": order_id,
                "status": status,
                "driver_id": driver_id,
                "notes": notes
            }
            
            response = requests.post(f"{self.backend_url}/api/delivery-status", json=status_data)
            return response.status_code == 200
            
        except Exception as e:
            print(f"Status update error: {e}")
            return False

delivery_manager = DeliveryStatusManager()