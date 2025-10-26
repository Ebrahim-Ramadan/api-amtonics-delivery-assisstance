# # backend/database.py
# from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
# from sqlalchemy.ext.declarative import declarative_base
# from sqlalchemy.orm import sessionmaker, relationship
# from datetime import datetime
# import os
# from config import config

# # Database setup
# engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
# SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Base = declarative_base()

# class User(Base):
#     __tablename__ = "users"
    
#     id = Column(Integer, primary_key=True, index=True)
#     username = Column(String(50), unique=True, index=True, nullable=False)
#     password_hash = Column(String(255), nullable=False)
#     role = Column(String(20), nullable=False)  # 'admin', 'driver'
#     full_name = Column(String(100))
#     email = Column(String(100))
#     phone = Column(String(20))
#     is_active = Column(Boolean, default=True)
#     created_at = Column(DateTime, default=datetime.utcnow)

# class DriverLocation(Base):
#     __tablename__ = "driver_locations"
    
#     id = Column(Integer, primary_key=True, index=True)
#     driver_id = Column(String(100), index=True)
#     driver_name = Column(String(100))
#     lat = Column(Float)
#     lng = Column(Float)
#     timestamp = Column(DateTime, default=datetime.utcnow)
#     status = Column(String(20), default="active")
#     speed = Column(Float, default=0)
#     battery = Column(String(20), default="Unknown")

# class Order(Base):
#     __tablename__ = "orders"
    
#     id = Column(Integer, primary_key=True, index=True)
#     order_id = Column(String(50), unique=True, index=True)
#     customer_name = Column(String(100))
#     customer_address = Column(String)
#     customer_detailed_address = Column(String)
#     customer_phone = Column(String(20))
#     business_name = Column(String(100))
#     latitude = Column(Float)
#     longitude = Column(Float)
#     driver_assigned = Column(String(100))
#     cluster_id = Column(Integer)
#     priority = Column(String(20), default="normal")
#     status = Column(String(20), default="assigned")
#     created_at = Column(DateTime, default=datetime.utcnow)

# class DeliveryStatus(Base):
#     __tablename__ = "delivery_status"
    
#     id = Column(Integer, primary_key=True, index=True)
#     order_id = Column(String(50), index=True)
#     status = Column(String(20))
#     driver_id = Column(String(100))
#     notes = Column(Text)
#     timestamp = Column(DateTime, default=datetime.utcnow)

# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()

# def create_tables():
#     # Create data directory if it doesn't exist
#     os.makedirs("data", exist_ok=True)
#     Base.metadata.create_all(bind=engine)
#     print("✅ Database tables created successfully!")

# backend/database.py
# backend/database.py - Fix DriverLocation schema
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from config import config

# Database setup
engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # 'admin', 'driver', 'manager'
    full_name = Column(String(100), nullable=False)
    email = Column(String(100))
    phone = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    # Email verification and password reset
    is_email_verified = Column(Boolean, default=False)
    email_verification_token = Column(String(255), nullable=True)
    password_reset_token = Column(String(255), nullable=True)
    password_reset_expiry = Column(DateTime, nullable=True)
    # Relationships
    driver_profile = relationship("Driver", back_populates="user", uselist=False)

class Driver(Base):
    __tablename__ = "drivers"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    driver_id = Column(String(20), unique=True, index=True)  # DRV001, DRV002, etc.
    vehicle_type = Column(String(50))  # bike, car, truck, motorcycle
    vehicle_number = Column(String(20))
    license_number = Column(String(50))
    capacity_kg = Column(Float, default=50.0)
    current_status = Column(String(20), default="available")  # available, busy, offline, on_break
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="driver_profile")
    locations = relationship("DriverLocation", back_populates="driver")
    deliveries = relationship("DeliveryStatus", back_populates="driver")

class DriverLocation(Base):
    __tablename__ = "driver_locations"
    
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(String(20), ForeignKey("drivers.driver_id"))  # Use driver_id, not driver_name
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(20), default="active")
    speed = Column(Float, default=0)
    battery = Column(String(20), default="Unknown")
    accuracy = Column(Float)
    heading = Column(Float)
    
    # Relationships
    driver = relationship("Driver", back_populates="locations")

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), unique=True, index=True)
    barcode = Column(String(100), unique=True, index=True, nullable=True)  # Barcode for package scanning

    customer_name = Column(String(100))
    customer_address = Column(String)
    customer_detailed_address = Column(String)
    customer_phone = Column(String(20))
    business_name = Column(String(100))
    latitude = Column(Float)
    longitude = Column(Float)
    driver_assigned = Column(String(100))  # This stores the driver name
    cluster_id = Column(Integer)
    priority = Column(String(20), default="normal")
    status = Column(String(20), default="assigned")
    created_at = Column(DateTime, default=datetime.utcnow)

class DeliveryStatus(Base):
    __tablename__ = "delivery_status"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50))
    status = Column(String(20))
    driver_id = Column(String(20), ForeignKey("drivers.driver_id"))
    notes = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    photo_url = Column(String(255))
    
    # Relationships
    driver = relationship("Driver", back_populates="deliveries")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully!")

# --- Barcode Scan Audit Log ---
class BarcodeScanLog(Base):
    __tablename__ = "barcode_scan_logs"
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(String(20), index=True)
    driver_name = Column(String(100))
    barcode = Column(String(100), index=True)
    order_id = Column(String(50), index=True)
    scan_time = Column(DateTime, default=datetime.utcnow)
    success = Column(Boolean, default=False)
    message = Column(String(255))