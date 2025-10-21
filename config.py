# config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Keys
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')
    GOOGLE_MAPS_API_KEY = ''  # Your API key
    
    # Database
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./delivery.db')
    
    # Backend
    BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:8000')
    
    # App Settings - UPDATED TO KUWAIT COORDINATES
    DEPOT_LOCATION = (29.3759, 47.9774)  # Kuwait City coordinates
    DEFAULT_URGENT_BUSINESSES = ["Restaurant", "Pharmacy", "Medical", "Food"]

    # Security
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')

config = Config()