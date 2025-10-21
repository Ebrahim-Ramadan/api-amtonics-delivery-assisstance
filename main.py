# Admin: Edit order
@app.post("/api/admin-edit-order")
async def admin_edit_order(
    order_id: str = Form(...),
    customer_name: str = Form(None),
    customer_address: str = Form(None),
    customer_detailed_address: str = Form(None),
    customer_phone: str = Form(None),
    business_name: str = Form(None),
    driver_assigned: str = Form(None),
    status: str = Form(None),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        return JSONResponse({"success": False, "error": "Order not found"}, status_code=404)
    if customer_name is not None:
        order.customer_name = customer_name
    if customer_address is not None:
        order.customer_address = customer_address
    if customer_detailed_address is not None:
        order.customer_detailed_address = customer_detailed_address
    if customer_phone is not None:
        order.customer_phone = customer_phone
    if business_name is not None:
        order.business_name = business_name
    if driver_assigned is not None:
        order.driver_assigned = driver_assigned
    if status is not None:
        order.status = status
    db.commit()
    return JSONResponse({"success": True, "message": "Order updated"})

# Admin: Cancel (delete) order
@app.post("/api/admin-cancel-order")
async def admin_cancel_order(order_id: str = Form(...), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        return JSONResponse({"success": False, "error": "Order not found"}, status_code=404)
    db.delete(order)
    db.commit()
    return JSONResponse({"success": True, "message": "Order cancelled/deleted"})
# Proof of delivery upload endpoint
import shutil
from fastapi import UploadFile
@app.post("/api/upload-proof-of-delivery")
async def upload_proof_of_delivery(
    order_id: str = Form(...),
    driver_id: str = Form(...),
    status: str = Form("delivered"),
    notes: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Save file
    os.makedirs("uploads/proof", exist_ok=True)
    filename = f"{order_id}_{driver_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    file_path = os.path.join("uploads/proof", filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    # Create delivery status record
    delivery_status = DeliveryStatus(
        order_id=order_id,
        status=status,
        driver_id=driver_id,
        notes=notes,
        photo_url=file_path
    )
    db.add(delivery_status)
    # Update order status
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if order:
        order.status = status
    db.commit()
    return JSONResponse({"success": True, "message": "Proof of delivery uploaded", "photo_url": file_path})
# Password reset and email verification endpoints
from fastapi import BackgroundTasks

# Request password reset
@app.post("/api/request-password-reset")
async def request_password_reset(username: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not user.email:
        return JSONResponse({"success": False, "error": "User not found or no email set"}, status_code=404)
    token, expiry = auth_service.set_password_reset(db, user)
    reset_link = f"http://localhost:8000/reset-password?token={token}"
    auth_service.send_email(user.email, "Password Reset Request", f"Reset your password: {reset_link}\nExpires: {expiry}")
    return JSONResponse({"success": True, "message": "Password reset email sent"})

# Reset password
@app.post("/api/reset-password")
async def reset_password(token: str = Form(...), new_password: str = Form(...), db: Session = Depends(get_db)):
    success, message = auth_service.reset_password(db, token, new_password)
    if success:
        return JSONResponse({"success": True, "message": message})
    else:
        return JSONResponse({"success": False, "error": message}, status_code=400)

# Request email verification
@app.post("/api/request-email-verification")
async def request_email_verification(user_id: int = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.email:
        return JSONResponse({"success": False, "error": "User not found or no email set"}, status_code=404)
    token = auth_service.set_email_verification(db, user)
    verify_link = f"http://localhost:8000/verify-email?token={token}"
    auth_service.send_email(user.email, "Verify Your Email", f"Verify your email: {verify_link}")
    return JSONResponse({"success": True, "message": "Verification email sent"})

# Verify email
@app.get("/api/verify-email")
async def verify_email(token: str, db: Session = Depends(get_db)):
    if auth_service.verify_email(db, token):
        return JSONResponse({"success": True, "message": "Email verified successfully"})
    else:
        return JSONResponse({"success": False, "error": "Invalid or expired token"}, status_code=400)

from fastapi import FastAPI, Request, Form, UploadFile, File, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import pandas as pd
import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Optional
import aiofiles
from contextlib import asynccontextmanager
import traceback


# Import database models
from backend.database import User, Driver, Order, DriverLocation, DeliveryStatus, get_db, create_tables
from backend.auth_service import auth_service
from modules.core_minimal import (
    DEFAULT_DEPOT, DEFAULT_URGENT_BUSINESSES,
    geocode_df, add_priority_and_timewindows, cluster_orders,
    build_google_time_matrix, build_haversine_time_matrix,
    Customers, solve_vrp_enhanced, get_visit_order_for_drivers,
    plot_routes_folium
)
from config import config

# Simple session storage
user_sessions = {}


def safe_str_col(df, col):
    if col in df.columns:
        return df[col].fillna('').astype(str)
    else:
        return pd.Series(['']*len(df))
    
    
# Simple authentication
def authenticate_user(username: str, password: str, role: str):
    demo_users = {
        "admin": {"password": "admin123", "role": "admin", "full_name": "Administrator"},
        "driver1": {"password": "driver123", "role": "driver", "full_name": "Driver One"},
        "driver2": {"password": "driver123", "role": "driver", "full_name": "Driver Two"},
        "driver3": {"password": "driver123", "role": "driver", "full_name": "Driver Three"}
    }
    
    user = demo_users.get(username)
    if not user:
        return False
    if user["password"] != password:
        return False
    if user["role"] != role:
        return False
    return user

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    return user_sessions.get(token)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_tables()
    print("🚀 Delivery Management System started!")
    yield
    # Shutdown
    print("🛑 Delivery Management System stopped")

app = FastAPI(
    title="Delivery Management System", 
    version="2.0.0",
    lifespan=lifespan
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Create necessary directories
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("static/img", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("uploads", exist_ok=True)
os.makedirs("data", exist_ok=True)

# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    user = get_current_user(request)
    return templates.TemplateResponse("index.html", {"request": request, "user": user})

@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "admin":
        return RedirectResponse("/login")
    return templates.TemplateResponse("admin.html", {"request": request, "user": user})

@app.get("/driver", response_class=HTMLResponse)
async def driver_dashboard(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "driver":
        return RedirectResponse("/login")
    return templates.TemplateResponse("driver.html", {"request": request, "user": user})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/logout")
async def logout():
    response = RedirectResponse("/")
    response.delete_cookie("access_token")
    return response

# API Endpoints
@app.post("/api/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user, message = auth_service.authenticate_user(db, username, password)
    
    if not user:
        raise HTTPException(status_code=401, detail=message)
    
    # Create session token
    token = str(uuid.uuid4())
    user_data = {
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
        "full_name": user.full_name
    }
    
    # Add driver info if user is a driver
    if user.role == "driver":
        driver = auth_service.get_driver_profile(db, user.id)
        if driver:
            user_data["driver_id"] = driver.driver_id
            user_data["vehicle_type"] = driver.vehicle_type
    
    user_sessions[token] = user_data
    
    response = JSONResponse({
        "success": True, 
        "message": message,
        "user": user_sessions[token]
    })
    
    # Set cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=3600,
        expires=3600
    )
    
    return response
# Safe conversion function
def safe_str_col(df, col):
    """
    Ensure column exists and convert all values to string safely.
    Fill missing values with empty string.
    """
    if col in df.columns:
        return df[col].astype(str).fillna('')
    else:
        return pd.Series([''] * len(df))

@app.post("/api/upload-orders")
async def upload_orders(
    file: UploadFile = File(...),
    num_drivers: int = Form(3),
    driver_names: str = Form("Driver 1, Driver 2, Driver 3"),
    use_google: bool = Form(False),
    api_key: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        # Save uploaded file
        file_path = f"uploads/{file.filename}"
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
        
        # Load Excel
        df = pd.read_excel(file_path)

        # Correct required columns mapping
        required_cols_mapping = {
            "Recipient Name": "CustomerName",
            "City": "City",
            "Village": "Village",
            "Street": "Street",
            "Recipient Phone": "CustomerPhone",
            "Sender Business Name": "BusinessName"
        }

        # Check missing required columns
        missing_cols = [col for col in required_cols_mapping if col not in df.columns]
        if missing_cols:
            return JSONResponse({
                "success": False,
                "error": f"Missing required columns: {missing_cols}"
            })

        # Rename columns
        df = df.rename(columns=required_cols_mapping)

        # Ensure OrderID exists
        if "OrderID" not in df.columns:
            df["OrderID"] = df.index + 1

        # Build FullAddress safely
        df["FullAddress"] = (
            safe_str_col(df, "City") + ", " +
            safe_str_col(df, "Village") + ", " +
            safe_str_col(df, "Street")
        )
        # Clean repeated/trailing commas
        df["FullAddress"] = df["FullAddress"].str.replace(r'(, )+', ', ', regex=True).str.strip(', ')

        # Drop rows missing essential info
        df = df.dropna(subset=["OrderID", "FullAddress", "BusinessName"]).reset_index(drop=True)

        # Geocode FullAddress if needed
        df = geocode_df(df, address_col="FullAddress", api_key=api_key if use_google else None)
        print("✅ Sample of processed orders:")
        print(df[["FullAddress", "Latitude", "Longitude"]].head())

        # Add priority, time windows, clustering
        df = add_priority_and_timewindows(df, DEFAULT_URGENT_BUSINESSES)
        df = cluster_orders(df, num_drivers)

        # Ensure ClusterID is numeric
        df["ClusterID"] = pd.to_numeric(df["ClusterID"], errors="coerce").fillna(0).astype(int)

        # Parse driver names
        driver_names_list = [name.strip() for name in driver_names.split(",") if name.strip()]
        while len(driver_names_list) < num_drivers:
            driver_names_list.append(f"Driver {len(driver_names_list) + 1}")

        # Clear existing orders
        db.query(Order).delete()

        # Save to DB with driver assignment
        for _, row in df.iterrows():
            driver_name = driver_names_list[row["ClusterID"] % len(driver_names_list)]
            
            order = Order(
                order_id=str(row["OrderID"]),
                barcode=str(row["Barcode"]),  # ADD THIS - use the barcode from Excel
                customer_name=row["CustomerName"],
                customer_address=row["CustomerAddress"],
                customer_detailed_address=row["CustomerDetailedAddress"],
                customer_phone=str(row["CustomerPhone"]),
                business_name=row["BusinessName"],
                latitude=row.get("Latitude"),
                longitude=row.get("Longitude"),
                driver_assigned=driver_name,
                cluster_id=int(row["ClusterID"])
            )
            db.add(order)
        
        db.commit()
        
        return JSONResponse({
            "success": True, 
            "message": f"Processed {len(df)} orders with barcodes",
            "orders_count": len(df),
            "drivers_assigned": driver_names_list
        })
        
    except Exception as e:
        db.rollback()
        return JSONResponse({"success": False, "error": str(e)})


@app.get("/api/driver-orders/{driver_name}")
async def get_driver_orders(driver_name: str, db: Session = Depends(get_db)):
    orders = db.query(Order).filter(Order.driver_assigned == driver_name).all()
    
    orders_data = []
    for order in orders:
        orders_data.append({
            "OrderID": order.order_id,
            "CustomerName": order.customer_name,
            "CustomerAddress": order.customer_address,
            "CustomerDetailedAddress": order.customer_detailed_address,
            "CustomerPhone": order.customer_phone,
            "BusinessName": order.business_name,
            "Latitude": order.latitude,
            "Longitude": order.longitude,
            "Driver": order.driver_assigned,
            "Status": order.status
        })
    
    return JSONResponse({"orders": orders_data})

@app.get("/api/all-orders")
async def get_all_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).all()
    
    orders_data = []
    for order in orders:
        orders_data.append({
            "OrderID": order.order_id,
            "CustomerName": order.customer_name,
            "Driver": order.driver_assigned,
            "Status": order.status,
            "BusinessName": order.business_name
        })
    
    return JSONResponse({"orders": orders_data})

@app.post("/api/update-location")
async def update_location(
    driver_id: str = Form(...),
    driver_name: str = Form(...), 
    lat: float = Form(...),
    lng: float = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Create a simple driver location without complex relationships
        location = DriverLocation(
            driver_id=driver_id,
            lat=lat,
            lng=lng,
            status="active"
        )
        db.add(location)
        db.commit()
        
        return JSONResponse({"success": True, "message": "Location updated"})

    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})

@app.get("/api/driver-locations")
async def get_driver_locations(db: Session = Depends(get_db)):
    try:
        # Get recent locations (last 5 minutes)
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        
        locations = db.query(DriverLocation).filter(
            DriverLocation.timestamp >= five_min_ago
        ).order_by(DriverLocation.timestamp.desc()).all()
        
        # Get latest location for each driver
        locations_data = {}
        for loc in locations:
            if loc.driver_id not in locations_data:
                locations_data[loc.driver_id] = {
                    "lat": loc.lat,
                    "lng": loc.lng,
                    "timestamp": loc.timestamp.isoformat(),
                    "status": loc.status
                }
        
        return JSONResponse(locations_data)

    
    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})

@app.post("/api/update-delivery-status")
async def update_delivery_status(
    order_id: str = Form(...),
    status: str = Form(...),
    driver_id: str = Form(...),
    notes: str = Form(""),
    db: Session = Depends(get_db)
):
    try:
        # Create status history
        delivery_status = DeliveryStatus(
            order_id=order_id,
            status=status,
            driver_id=driver_id,
            notes=notes
        )
        db.add(delivery_status)
        
        # Update order status
        order = db.query(Order).filter(Order.order_id == order_id).first()
        if order:
            order.status = status
        
        db.commit()
        
        return JSONResponse({
            "success": True, 
            "message": f"Order {order_id} marked as {status}",
            "order_id": order_id,
            "status": status
        })
        
    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})

@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    try:
        total_orders = db.query(Order).count()
        delivered_orders = db.query(Order).filter(Order.status == "delivered").count()
        
        # Active drivers (locations in last 5 minutes)
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        
        # Get active driver IDs from locations
        active_driver_locations = db.query(DriverLocation).filter(
            DriverLocation.timestamp >= five_min_ago
        ).distinct(DriverLocation.driver_id).all()
        
        active_drivers = len(active_driver_locations)
        
        return JSONResponse({
            "total_orders": total_orders,
            "delivered_orders": delivered_orders,
            "pending_orders": total_orders - delivered_orders,
            "active_drivers": active_drivers,
            "delivery_rate": (delivered_orders / total_orders * 100) if total_orders > 0 else 0
        })
    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})

# Add these imports at the top
from backend.auth_service import auth_service

# Add these API endpoints after your existing endpoints
@app.post("/api/register")
async def register_user(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    full_name: str = Form(...),
    email: str = Form(None),
    phone: str = Form(None),
    db: Session = Depends(get_db)
):
    """Register a new user"""
    user, message = auth_service.create_user(db, username, password, role, full_name, email, phone)
    
    if user:
        return JSONResponse({
            "success": True,
            "message": message,
            "user_id": user.id,
            "username": user.username,
            "role": user.role
        })
    else:
        return JSONResponse({
            "success": False,
            "error": message
        }, status_code=400)

@app.post("/api/change-password")
async def change_password(
    user_id: int = Form(...),
    old_password: str = Form(...),
    new_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Change user password"""
    success, message = auth_service.change_password(db, user_id, old_password, new_password)
    
    if success:
        return JSONResponse({"success": True, "message": message})
    else:
        return JSONResponse({"success": False, "error": message}, status_code=400)

@app.get("/api/users")
async def get_all_users(db: Session = Depends(get_db)):
    """Get all users (admin only)"""
    users = db.query(User).all()
    
    users_data = []
    for user in users:
        user_data = {
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "is_active": user.is_active,
            "last_login": user.last_login.isoformat() if user.last_login else None
        }
        
        # Add driver info if user is a driver
        if user.role == "driver":
            driver = auth_service.get_driver_profile(db, user.id)
            if driver:
                user_data["driver_id"] = driver.driver_id
                user_data["vehicle_type"] = driver.vehicle_type
                user_data["current_status"] = driver.current_status
        
        users_data.append(user_data)
    
    return JSONResponse({"users": users_data})

@app.post("/api/update-driver-profile")
async def update_driver_profile(
    user_id: int = Form(...),
    vehicle_type: str = Form(None),
    vehicle_number: str = Form(None),
    license_number: str = Form(None),
    capacity_kg: float = Form(None),
    db: Session = Depends(get_db)
):
    """Update driver profile"""
    driver = db.query(Driver).filter(Driver.user_id == user_id).first()
    if not driver:
        return JSONResponse({"success": False, "error": "Driver profile not found"}, status_code=404)
    
    if vehicle_type:
        driver.vehicle_type = vehicle_type
    if vehicle_number:
        driver.vehicle_number = vehicle_number
    if license_number:
        driver.license_number = license_number
    if capacity_kg:
        driver.capacity_kg = capacity_kg
    
    db.commit()
    
    return JSONResponse({"success": True, "message": "Driver profile updated"})

@app.get("/users", response_class=HTMLResponse)
async def users_management(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "admin":
        return RedirectResponse("/login")
    return templates.TemplateResponse("users.html", {"request": request, "user": user})

# Error handler
@app.exception_handler(404)
async def not_found(request: Request, exc: Exception):
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)

@app.post("/api/admin-change-password")
async def admin_change_password(
    user_id: int = Form(...),
    new_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Admin change user password (without requiring old password)"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return JSONResponse({"success": False, "error": "User not found"}, status_code=404)
        
        # Update password directly (admin privilege)
        user.password_hash = auth_service.hash_password(new_password)
        db.commit()
        
        return JSONResponse({
            "success": True, 
            "message": f"Password updated for {user.username}"
        })
        
    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})


@app.post("/api/bulk-update-delivery-status")
async def bulk_update_delivery_status(
    driver_name: str = Form(...),
    status: str = Form(...),
    db: Session = Depends(get_db)
):
    """Bulk update delivery status for all orders of a driver"""
    try:
        # Get driver's orders
        orders = db.query(Order).filter(Order.driver_assigned == driver_name).all()
        
        if not orders:
            return JSONResponse({
                "success": False, 
                "error": f"No orders found for driver: {driver_name}"
            })
        
        updated_count = 0
        for order in orders:
            # Create status history
            delivery_status = DeliveryStatus(
                order_id=order.order_id,
                status=status,
                driver_id=driver_name,
                notes=f"Bulk status update to {status}"
            )
            db.add(delivery_status)
            
            # Update order status
            order.status = status
            updated_count += 1
        
        db.commit()
        
        return JSONResponse({
            "success": True, 
            "message": f"Updated {updated_count} orders to '{status}' status",
            "updated_count": updated_count
        })
        
    except Exception as e:
     db.rollback()
     print("Error occurred:", e)
     traceback.print_exc()
     return JSONResponse({"success": False, "error": str(e)})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)