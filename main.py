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
from backend.database import User, Driver, Order, DriverLocation, DeliveryStatus, BarcodeScanLog, get_db, create_tables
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

# Helper functions
def safe_str_col(df, col):
    if col in df.columns:
        return df[col].fillna('').astype(str)
    else:
        return pd.Series(['']*len(df))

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
    create_tables()
    print("🚀 Delivery Management System started!")
    yield
    print("🛑 Delivery Management System stopped")

# Instantiate FastAPI app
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

# Endpoint definitions
@app.get("/api/admin/orders/search")
async def search_orders(
    status: str = None,
    driver: str = None,
    barcode: str = None,
    business: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    if driver:
        query = query.filter(Order.driver_assigned == driver)
    if barcode:
        query = query.filter(Order.barcode == barcode)
    if business:
        query = query.filter(Order.business_name.ilike(f"%{business}%"))
    orders = query.all()
    orders_data = []
    for order in orders:
        orders_data.append({
            "OrderID": order.order_id,
            "Barcode": order.barcode,
            "CustomerName": order.customer_name,
            "Driver": order.driver_assigned,
            "Status": order.status,
            "BusinessName": order.business_name
        })
    return JSONResponse({"orders": orders_data})

@app.get("/api/driver-route/{driver_name}")
async def get_driver_route(driver_name: str, api_key: str = None, db: Session = Depends(get_db)):
    orders = db.query(Order).filter(Order.driver_assigned == driver_name, Order.status != "delivered").all()
    if not orders:
        return JSONResponse({"success": False, "message": "No orders assigned to this driver."}, status_code=404)
    orders_coords = [(o.latitude, o.longitude) for o in orders if o.latitude and o.longitude]
    if not orders_coords:
        return JSONResponse({"success": False, "message": "No valid coordinates for this driver's orders."}, status_code=400)
    from modules.core_minimal import DEFAULT_DEPOT, get_route_for_driver
    route_info = get_route_for_driver(api_key, DEFAULT_DEPOT, orders_coords, driver_name)
    if not route_info:
        return JSONResponse({"success": False, "message": "Route optimization failed."}, status_code=500)
    return JSONResponse({
        "success": True,
        "route": route_info
    })

@app.get("/api/driver-locations/latest")
async def get_latest_driver_locations(db: Session = Depends(get_db)):
    driver_ids = [d.driver_id for d in db.query(Driver).all()]
    latest_locations = {}
    for driver_id in driver_ids:
        loc = db.query(DriverLocation).filter(DriverLocation.driver_id == driver_id).order_by(DriverLocation.timestamp.desc()).first()
        if loc:
            latest_locations[driver_id] = {
                "lat": loc.lat,
                "lng": loc.lng,
                "timestamp": loc.timestamp.isoformat(),
                "status": loc.status,
                "speed": loc.speed,
                "battery": loc.battery,
                "accuracy": loc.accuracy,
                "heading": loc.heading
            }
    return JSONResponse(latest_locations)

@app.post("/api/verify-barcode")
async def verify_barcode(
    driver_id: str = Form(...),
    driver_name: str = Form(...),
    barcode: str = Form(...),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.barcode == barcode).first()
    if not order:
        log = BarcodeScanLog(
            driver_id=driver_id,
            driver_name=driver_name,
            barcode=barcode,
            order_id=None,
            success=False,
            message="Barcode not found in any order."
        )
        db.add(log)
        db.commit()
        return JSONResponse({"success": False, "message": "Barcode not found in any order."}, status_code=404)
    assigned = (order.driver_assigned == driver_name)
    log = BarcodeScanLog(
        driver_id=driver_id,
        driver_name=driver_name,
        barcode=barcode,
        order_id=order.order_id,
        success=assigned,
        message=("Scan success" if assigned else "Barcode not assigned to this driver.")
    )
    db.add(log)
    db.commit()
    if assigned:
        return JSONResponse({"success": True, "message": "Scan success. Order is assigned to this driver.", "order_id": order.order_id})
    else:
        return JSONResponse({"success": False, "message": "Barcode not assigned to this driver.", "order_id": order.order_id}, status_code=403)

# Add remaining endpoints here (e.g., /api/login, /api/upload-orders, etc.)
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

@app.post("/api/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user, message = auth_service.authenticate_user(db, username, password)
    if not user:
        raise HTTPException(status_code=401, detail=message)
    token = str(uuid.uuid4())
    user_data = {
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
        "full_name": user.full_name
    }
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
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=3600,
        expires=3600
    )
    return response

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
        file_path = f"uploads/{file.filename}"
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
        df = pd.read_excel(file_path)
        required_cols_mapping = {
            "Recipient Name": "CustomerName",
            "City": "City",
            "Village": "Village",
            "Street": "Street",
            "Recipient Phone": "CustomerPhone",
            "Sender Business Name": "BusinessName"
        }
        missing_cols = [col for col in required_cols_mapping if col not in df.columns]
        if missing_cols:
            return JSONResponse({
                "success": False,
                "error": f"Missing required columns: {missing_cols}"
            })
        df = df.rename(columns=required_cols_mapping)
        if "OrderID" not in df.columns:
            df["OrderID"] = df.index + 1
        df["FullAddress"] = (
            safe_str_col(df, "City") + ", " +
            safe_str_col(df, "Village") + ", " +
            safe_str_col(df, "Street")
        )
        df["FullAddress"] = df["FullAddress"].str.replace(r'(, )+', ', ', regex=True).str.strip(', ')
        df = df.dropna(subset=["OrderID", "FullAddress", "BusinessName"]).reset_index(drop=True)
        # Always use the default Google Maps API key for geocoding
        df = geocode_df(df, address_col="FullAddress", api_key="AIzaSyC6gLmIpsEXYjrQksZyevvN66YHJDzS7K8")
        print("✅ Sample of processed orders:")
        print(df[["FullAddress", "Latitude", "Longitude"]].head())
        df = add_priority_and_timewindows(df, DEFAULT_URGENT_BUSINESSES)
        df = cluster_orders(df, num_drivers)
        df["ClusterID"] = pd.to_numeric(df["ClusterID"], errors="coerce").fillna(0).astype(int)
        driver_names_list = [name.strip() for name in driver_names.split(",") if name.strip()]
        while len(driver_names_list) < num_drivers:
            driver_names_list.append(f"Driver {len(driver_names_list) + 1}")
        db.query(Order).delete()
        for _, row in df.iterrows():
            driver_name = driver_names_list[row["ClusterID"] % len(driver_names_list)]
            order = Order(
                order_id=str(row["OrderID"]),
                barcode=str(row["Barcode"]),  # Ensure Barcode column exists in Excel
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
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        locations = db.query(DriverLocation).filter(
            DriverLocation.timestamp >= five_min_ago
        ).order_by(DriverLocation.timestamp.desc()).all()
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
        delivery_status = DeliveryStatus(
            order_id=order_id,
            status=status,
            driver_id=driver_id,
            notes=notes
        )
        db.add(delivery_status)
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
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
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
    success, message = auth_service.change_password(db, user_id, old_password, new_password)
    if success:
        return JSONResponse({"success": True, "message": message})
    else:
        return JSONResponse({"success": False, "error": message}, status_code=400)

@app.get("/api/users")
async def get_all_users(db: Session = Depends(get_db)):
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

@app.exception_handler(404)
async def not_found(request: Request, exc: Exception):
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)

@app.post("/api/admin-change-password")
async def admin_change_password(
    user_id: int = Form(...),
    new_password: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return JSONResponse({"success": False, "error": "User not found"}, status_code=404)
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
    try:
        orders = db.query(Order).filter(Order.driver_assigned == driver_name).all()
        if not orders:
            return JSONResponse({
                "success": False,
                "error": f"No orders found for driver: {driver_name}"
            })
        updated_count = 0
        for order in orders:
            delivery_status = DeliveryStatus(
                order_id=order.order_id,
                status=status,
                driver_id=driver_name,
                notes=f"Bulk status update to {status}"
            )
            db.add(delivery_status)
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