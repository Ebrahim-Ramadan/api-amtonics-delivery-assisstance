# backend/models.py - Pydantic models for request/response
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class OrderCreate(BaseModel):
    order_id: str
    customer_name: str
    customer_address: str
    customer_detailed_address: str
    customer_phone: str
    business_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class OrderResponse(BaseModel):
    OrderID: str
    CustomerName: str
    CustomerAddress: str
    CustomerDetailedAddress: str
    CustomerPhone: str
    BusinessName: str
    Latitude: Optional[float]
    Longitude: Optional[float]
    Driver: Optional[str]
    Status: Optional[str]

class LocationUpdate(BaseModel):
    driver_id: str
    driver_name: str
    lat: float
    lng: float
    status: Optional[str] = "active"

class DeliveryStatusUpdate(BaseModel):
    order_id: str
    status: str
    driver_id: str
    notes: Optional[str] = ""

class LoginRequest(BaseModel):
    username: str
    password: str
    role: str

class ProcessOrdersRequest(BaseModel):
    num_drivers: int
    driver_names: str
    use_google: bool = False
    api_key: Optional[str] = None