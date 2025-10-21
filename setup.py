# setup_simple.py
import subprocess
import sys
import os

def install_packages():
    """Install packages with compatibility fixes"""
    packages = [
        "streamlit==1.28.0",
        "pandas==2.0.3", 
        "folium==0.14.0",
        "numpy==1.24.3",
        "requests==2.31.0",
        "googlemaps==4.10.0",
        "polyline==2.0.1",
        "fastapi==0.104.1",
        "uvicorn==0.24.0",
        "sqlalchemy==2.0.23",
        "python-dotenv==1.0.0",
        "openpyxl==3.1.2",
        "geopy==2.3.0",
        "python-multipart==0.0.6"
    ]
    
    print("Installing core packages...")
    
    # Install setuptools and wheel first
    subprocess.check_call([sys.executable, "-m", "pip", "install", "setuptools==68.2.2", "wheel==0.41.3"])
    
    # Install packages one by one
    for package in packages:
        try:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        except subprocess.CalledProcessError:
            print(f"Failed to install {package}, trying with --use-pep517...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package, "--use-pep517"])

def create_database():
    """Initialize the database"""
    try:
        print("Creating database...")
        from backend.database import create_tables
        create_tables()
        print("Database created successfully!")
    except Exception as e:
        print(f"Database creation warning: {e}")
        print("You can create the database later when running the backend.")

if __name__ == "__main__":
    install_packages()
    create_database()
    print("✅ Setup completed successfully!")