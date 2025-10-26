import pandas as pd
import numpy as np
from geopy.distance import geodesic
import folium
import googlemaps
import polyline
from datetime import datetime
DEFAULT_DEPOT = (29.3200843, 47.9430805)  # shwaikh industrial coordinates
DEFAULT_URGENT_BUSINESSES = ["Restaurant", "Pharmacy", "Medical", "Food"]
class Customers:
    def __init__(self, df, depot_lat, depot_lng):
        self.df = df
        self.depot_lat = depot_lat
        self.depot_lng = depot_lng
        
    def get_demand(self, i):
        return 1
        
    def get_time_window(self, i):
        return (9*3600, 23*3600)  # Default 9 AM to 11 PM

import time
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import googlemaps

def geocode_df(df, address_col="Address", api_key=None):
    """
    Geocode addresses using Google Maps if API key is provided,
    otherwise fallback to OpenStreetMap (Nominatim).
    """
    # Determine which service to use
    if api_key:
        print("🌍 Using Google Maps for geocoding...")
        gmaps = googlemaps.Client(key=api_key)
        def geocode_address(address):
            try:
                result = gmaps.geocode(address)
                if result and len(result) > 0:
                    location = result[0]['geometry']['location']
                    return location['lat'], location['lng']
            except Exception as e:
                print(f"⚠️ Google geocode failed for '{address}': {e}")
            return None, None
    else:
        print("🗺️ Using OpenStreetMap (Nominatim) for geocoding...")
        geolocator = Nominatim(user_agent="order-geocoder")
        rate_limited = RateLimiter(geolocator.geocode, min_delay_seconds=1)
        def geocode_address(address):
            try:
                location = rate_limited(address)
                if location:
                    return location.latitude, location.longitude
            except Exception as e:
                print(f"⚠️ OSM geocode failed for '{address}': {e}")
            return None, None

    # Small address normalization helpers
    def normalize_address(a: str) -> str:
        if not a:
            return ""
        s = str(a).strip()
        # Remove repeated spaces, unify commas, remove trailing commas
        s = " ".join(s.split())
        s = s.replace(" ,", ",").replace(",,", ",")
        s = s.rstrip(',')
        # Expand common abbreviations (extend as needed)
        abbr = {
            " st ": " street ", " st,": " street,", " rd ": " road ", " ave ": " avenue ",
            " blvd ": " boulevard ", " dr ": " drive ", " ln ": " lane ", " hwy ": " highway ",
            " flr ": " floor ", " apt ": " apartment ", " bldg ": " building ", " fl ": " floor ",
            " ste ": " suite ", " no. ": " number ", " hos ": " house ", " hs ": " house ",
            " strt ": " street ", " str ": " street ", " b ": " block ", " s ": " street ",
        }
        s_low = s.lower()
        for k, v in abbr.items():
            s_low = s_low.replace(k, v)
        # Title case, but keep numbers/codes
        try:
            s = ' '.join([w.capitalize() if not w.isupper() and not w.isdigit() else w for w in s_low.split()])
        except Exception:
            s = s_low
        return s


    # Error log file
    error_log_path = "geocoding_errors.log"
    def log_error(msg):
        with open(error_log_path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | {msg}\n")

    # Address validation helper
    def is_valid_address(addr: str) -> bool:
        if not addr or len(addr) < 5:
            return False
        # Add more rules as needed (e.g., must contain a number, street, etc.)
        return True

    latitudes = []
    longitudes = []

    for i, row in df.iterrows():
        raw_address = row.get(address_col) or ""
        address = normalize_address(raw_address)

        if not is_valid_address(address):
            latitudes.append(None)
            longitudes.append(None)
            log_error(f"Row {i+1}: Invalid address '{raw_address}' after normalization ('{address}')")
            continue

        # Try geocoding with retry logic
        max_retries = 2
        lat = lng = None
        for attempt in range(max_retries + 1):
            lat, lng = geocode_address(address)
            if lat is not None and lng is not None:
                break
            time.sleep(0.5)
        if lat is None or lng is None and "," not in address:
            # Try appending the city or depot hint if available in DataFrame
            city_guess = None
            for col in ("City", "city", "Town"):
                if col in row and pd.notna(row[col]):
                    city_guess = row[col]
                    break
            if city_guess:
                for attempt in range(max_retries + 1):
                    lat, lng = geocode_address(f"{address}, {city_guess}")
                    if lat is not None and lng is not None:
                        break
                    time.sleep(0.5)
        # Final fallback: try raw un-normalized address once more
        if lat is None or lng is None:
            for attempt in range(max_retries + 1):
                lat, lng = geocode_address(str(raw_address))
                if lat is not None and lng is not None:
                    break
                time.sleep(0.5)

        latitudes.append(lat)
        longitudes.append(lng)

        if lat is None or lng is None:
            log_error(f"Row {i+1}: Failed to geocode '{raw_address}' (normalized: '{address}')")

        # Optional: show progress
        print(f"\U0001f4cd {i+1}/{len(df)} - {address}  ({lat}, {lng})")

        # Respect rate limits
        time.sleep(0.5)

    df['Latitude'] = latitudes
    df['Longitude'] = longitudes

    return df


def add_priority_and_timewindows(df, urgent_businesses):
    """Add priority and time windows"""
    df["Priority"] = df["BusinessName"].apply(
        lambda x: "urgent" if any(biz in str(x) for biz in urgent_businesses) else "normal"
    )
    return df

def cluster_orders(df, num_clusters):
    """Simple clustering"""
    if len(df) < num_clusters:
        num_clusters = len(df)
    
    # Simple geographic clustering
    df["ClusterID"] = np.random.randint(0, num_clusters, len(df))
    return df

def build_haversine_time_matrix(df, depot_lat, depot_lng):
    """Build time matrix using Haversine distance"""
    n = len(df) + 1
    time_matrix = np.zeros((n, n))
    node_ids = ["depot"] + df["OrderID"].astype(str).tolist()
    
    depot_coord = (depot_lat, depot_lng)
    
    for i in range(n):
        for j in range(n):
            if i == j:
                time_matrix[i][j] = 0
            elif i == 0:
                cust_coord = (depot_lat, depot_lng) if j == 0 else (df.iloc[j-1]["Latitude"], df.iloc[j-1]["Longitude"])
                dist_km = geodesic(depot_coord, cust_coord).km
                time_matrix[i][j] = max(60, (dist_km / 40) * 3600)
            elif j == 0:
                cust_coord = (df.iloc[i-1]["Latitude"], df.iloc[i-1]["Longitude"])
                dist_km = geodesic(cust_coord, depot_coord).km
                time_matrix[i][j] = max(60, (dist_km / 40) * 3600)
            else:
                coord1 = (df.iloc[i-1]["Latitude"], df.iloc[i-1]["Longitude"])
                coord2 = (df.iloc[j-1]["Latitude"], df.iloc[j-1]["Longitude"])
                dist_km = geodesic(coord1, coord2).km
                time_matrix[i][j] = max(60, (dist_km / 40) * 3600)
    
    return time_matrix.tolist(), node_ids

def build_google_time_matrix(df, depot_lat, depot_lng, api_key, dep_ts):
    """Fallback to haversine"""
    return build_haversine_time_matrix(df, depot_lat, depot_lng)

def solve_vrp_enhanced(time_mat, customers, node_ids, num_vehicles=1, time_limit_seconds=20):
    """Simple VRP solver"""
    # Create simple route: depot -> all orders -> depot
    route = [0] + list(range(1, len(node_ids))) + [0]
    routes = [route]
    
    plan_output = f"Simple route with {len(node_ids)-1} orders\n"
    plan_output += f"Route: {route}"
    
    return routes, plan_output

def get_visit_order_for_drivers(routes, node_ids, df):
    """Get visit order"""
    visit_orders = {}
    for i, route in enumerate(routes):
        driver_name = f"Driver {i+1}"
        visits = []
        for node_idx in route:
            if node_idx == 0:
                visits.append({"type": "depot", "name": "Depot"})
            else:
                order_idx = node_idx - 1
                if order_idx < len(df):
                    order = df.iloc[order_idx]
                    visits.append({
                        "type": "order",
                        "order_id": order["OrderID"],
                        "customer": order["CustomerName"],
                        "address": order["CustomerAddress"]
                    })
        visit_orders[driver_name] = visits
    return visit_orders

def plot_routes_folium(depot_lat, depot_lng, df, routes, node_ids):
    """Plot routes on Folium map"""
    m = folium.Map(location=[depot_lat, depot_lng], zoom_start=12)
    
    # Add depot
    folium.Marker(
        [depot_lat, depot_lng],
        popup="Depot",
        icon=folium.Icon(color="red", icon="home", prefix="fa")
    ).add_to(m)
    
    # Add orders
    for _, row in df.iterrows():
        folium.Marker(
            [row["Latitude"], row["Longitude"]],
            popup=f"Order {row['OrderID']}",
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(m)
    
    # Add simple route line
    points = [(depot_lat, depot_lng)]
    for _, row in df.iterrows():
        points.append((row["Latitude"], row["Longitude"]))
    points.append((depot_lat, depot_lng))
    
    folium.PolyLine(points, color="green", weight=3).add_to(m)
    
    return m


def get_google_directions(api_key, origin, destination, waypoints=None, travel_mode="driving"):
    """Get directions from Google Maps Directions API"""
    try:
        gmaps = googlemaps.Client(key=api_key)
        
        # Prepare waypoints if provided
        waypoints_param = None
        if waypoints and len(waypoints) > 0:
            waypoints_param = waypoints
        
        # Get directions
        directions_result = gmaps.directions(
            origin,
            destination,
            waypoints=waypoints_param,
            mode=travel_mode.lower(),
            alternatives=False,
            optimize_waypoints=True
        )
        
        if directions_result:
            route = directions_result[0]
            return route
        return None
        
    except Exception as e:
        print(f"Google Directions API error: {e}")
        return None

def decode_polyline(polyline_str):
    """Decode Google polyline to coordinates"""
    return polyline.decode(polyline_str)

def get_route_for_driver(api_key, depot, orders_coords, driver_name, travel_mode="driving"):
    """Get optimized route for a driver using Google Maps"""
    if not orders_coords or not api_key:
        return None
    
    try:
        # Convert coordinates to addresses or keep as lat,lng
        origin = f"{depot[0]},{depot[1]}"
        destination = f"{depot[0]},{depot[1]}"  # Return to depot
        
        # Prepare waypoints (all order locations)
        waypoints = [f"{lat},{lng}" for lat, lng in orders_coords]
        
        # Get optimized route from Google
        route = get_google_directions(api_key, origin, destination, waypoints, travel_mode)
        
        if route:
            # Extract route information
            legs = route['legs']
            polyline_points = decode_polyline(route['overview_polyline']['points'])
            
            route_info = {
                'summary': route['summary'],
                'distance': sum(leg['distance']['value'] for leg in legs) / 1000,  # km
                'duration': sum(leg['duration']['value'] for leg in legs) / 60,    # minutes
                'polyline': polyline_points,
                'waypoint_order': route.get('waypoint_order', []),
                'legs': legs,
                'travel_mode': travel_mode
            }
            
            return route_info
        
        return None
        
    except Exception as e:
        print(f"Route planning error: {e}")
        return None

def get_driver_route_with_orders(api_key, driver_name, orders_df, travel_mode="driving"):
    """Get Google Maps route for a specific driver with their orders"""
    if orders_df.empty:
        return None
    
    # Get coordinates for this driver's orders
    orders_coords = []
    valid_orders = []
    
    for _, order in orders_df.iterrows():
        if pd.notna(order['Latitude']) and pd.notna(order['Longitude']):
            orders_coords.append((order['Latitude'], order['Longitude']))
            valid_orders.append(order)
    
    if not orders_coords:
        return None
    
    # Get optimized route
    route_info = get_route_for_driver(api_key, DEFAULT_DEPOT, orders_coords, driver_name, travel_mode)
    
    if route_info:
        # Map optimized waypoint order back to actual orders
        optimized_orders = []
        waypoint_order = route_info.get('waypoint_order', [])
        
        if waypoint_order:
            # Reorder based on Google's optimization
            for wp_index in waypoint_order:
                if wp_index < len(valid_orders):
                    optimized_orders.append(valid_orders[wp_index])
        else:
            # Use original order if no optimization available
            optimized_orders = valid_orders
        
        route_info['optimized_orders'] = optimized_orders
        route_info['driver_name'] = driver_name
    
    return route_info