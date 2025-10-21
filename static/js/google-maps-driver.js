// // static/js/google-maps-driver.js - Updated with Kuwait location
// let map;
// let directionsService;
// let directionsRenderer;
// let currentRoute = null;
// let markers = [];
// let routeCalculated = false;
// let mapInitialized = false;

// // Your Google Maps API Key
// const GOOGLE_MAPS_API_KEY = 'AIzaSyC6gLmIpsEXYjrQksZyevvN66YHJDzS7K8';
// // Kuwait City coordinates
// const DEPOT_LOCATION = { lat: 29.3759, lng: 47.9774 };

// function initGoogleMap() {
//     // Check if Google Maps API is loaded
//     if (typeof google === 'undefined') {
//         console.error('Google Maps API not loaded');
//         showError('Google Maps failed to load. Please refresh the page.');
//         return;
//     }

//     try {
//         // Check if map container exists
//         const mapContainer = document.getElementById('googleMap');
//         if (!mapContainer) {
//             console.error('Map container not found');
//             return;
//         }

//         // Initialize map centered on Kuwait depot
//         map = new google.maps.Map(mapContainer, {
//             zoom: 12,
//             center: DEPOT_LOCATION,
//             mapTypeControl: true,
//             streetViewControl: true,
//             fullscreenControl: true,
//             zoomControl: true,
//             styles: [
//                 {
//                     "featureType": "poi",
//                     "stylers": [{ "visibility": "on" }]
//                 }
//             ]
//         });

//         directionsService = new google.maps.DirectionsService();
//         directionsRenderer = new google.maps.DirectionsRenderer({
//             map: map,
//             panel: document.getElementById('directionsPanel'),
//             suppressMarkers: false,
//             preserveViewport: false,
//             markerOptions: {
//                 visible: true
//             }
//         });

//         // Add depot marker
//         new google.maps.Marker({
//             position: DEPOT_LOCATION,
//             map: map,
//             title: 'Depot - Start & End Point',
//             icon: {
//                 url: 'http://maps.google.com/mapfiles/ms/icons/red-dot.png',
//                 scaledSize: new google.maps.Size(32, 32)
//             },
//             animation: google.maps.Animation.DROP
//         });

//         mapInitialized = true;
//         console.log('Google Maps initialized successfully with Kuwait location');
        
//     } catch (error) {
//         console.error('Error initializing Google Maps:', error);
//         showError('Error initializing Google Maps: ' + error.message);
//     }
// }



// function isMapInitialized() {
//     if (!mapInitialized || !map || !document.getElementById('googleMap')) {
//         console.warn('Map not initialized or container not found');
//         return false;
//     }
//     return true;
// }

// // Update the calculateRoute function to check map container
// async function calculateRoute() {
//     // Check if map container exists and is initialized
//     const mapContainer = document.getElementById('googleMap');
//     if (!mapContainer) {
//         showError('Map container not found. Please refresh the page.');
//         return;
//     }
    
//     if (!isMapInitialized()) {
//         showError('Google Maps is still loading. Please wait...');
//         return;
//     }
//     showLoading('Calculating optimized route...');

//     try {
//         // Load driver orders
//         const response = await fetch(`/api/driver-orders/${driverName}`);
//         const data = await response.json();

//         if (!data.orders || data.orders.length === 0) {
//             hideLoading();
//             showError('No orders found for this driver');
//             return;
//         }

//         console.log(`Found ${data.orders.length} orders for driver: ${driverName}`);

//         // Prepare waypoints - exclude depot from waypoints since it's start/end
//         const waypoints = data.orders.map(order => ({
//             location: new google.maps.LatLng(order.Latitude, order.Longitude),
//             stopover: true
//         }));

//         const request = {
//             origin: DEPOT_LOCATION,
//             destination: DEPOT_LOCATION,
//             waypoints: waypoints,
//             travelMode: google.maps.TravelMode[travelMode],
//             optimizeWaypoints: true,
//             provideRouteAlternatives: false,
//             drivingOptions: {
//                 departureTime: new Date(),
//                 trafficModel: 'bestguess'
//             }
//         };

//         directionsService.route(request, function(result, status) {
//             hideLoading();
            
//             if (status === 'OK') {
//                 directionsRenderer.setDirections(result);
//                 currentRoute = result;
//                 routeCalculated = true;
                
//                 // Display route information
//                 displayRouteInfo(result);
                
//                 // Update visit sequence based on optimized route
//                 updateVisitSequence(result, data.orders);
                
//                 showSuccess('Route calculated successfully!');
                
//             } else {
//                 handleRouteError(status);
//             }
//         });

//     } catch (error) {
//         hideLoading();
//         console.error('Error calculating route:', error);
//         showError('Error calculating route: ' + error.message);
//     }
// }

// // ... rest of your existing functions (displayRouteInfo, updateVisitSequence, etc.) remain the same ...

// // Update the refreshRoute function to check map initialization
// function refreshRoute() {
//     if (!isMapInitialized()) {
//         showError('Google Maps is not ready. Please wait for initialization.');
//         return;
//     }
    
//     if (document.getElementById('driverName').value) {
//         calculateRoute();
//     } else {
//         showError('Please enter your driver name first');
//     }
// }

// function recalculateRoute() {
//     refreshRoute(); // Alias for refreshRoute
// }

// // Update the startNavigation function to use Kuwait location
// function startNavigation() {
//     if (!currentRoute || !routeCalculated) {
//         showError('Please calculate a route first');
//         return;
//     }
    
//     try {
//         const route = currentRoute.routes[0];
//         const waypointOrder = route.waypoint_order || [];
        
//         // Build waypoints string for Google Maps URL
//         let waypointsParam = '';
//         if (waypointOrder.length > 0) {
//             const waypoints = waypointOrder.map(index => {
//                 const leg = route.legs[index + 1]; // +1 because of depot start
//                 if (leg) {
//                     return `${leg.end_location.lat()},${leg.end_location.lng()}`;
//                 }
//                 return '';
//             }).filter(wp => wp !== '');
            
//             waypointsParam = waypoints.join('|');
//         }
        
//         const origin = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
//         const destination = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
        
//         const travelMode = document.getElementById('travelMode').value.toLowerCase();
        
//         let googleMapsUrl = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${destination}`;
        
//         if (waypointsParam) {
//             googleMapsUrl += `&waypoints=${waypointsParam}`;
//         }
        
//         googleMapsUrl += `&travelmode=${travelMode}`;
        
//         // Open in new tab
//         window.open(googleMapsUrl, '_blank');
        
//         showSuccess('Opening Google Maps for navigation...');
        
//     } catch (error) {
//         console.error('Error starting navigation:', error);
//         showError('Error starting navigation: ' + error.message);
//     }
// }

// // Initialize map when page loads
// document.addEventListener('DOMContentLoaded', function() {
//     console.log('Initializing Google Maps with Kuwait location...');
    
//     // Load Google Maps API with your hardcoded API key
//     const script = document.createElement('script');
//     script.src = `https://maps.googleapis.com/maps/api/js?key=${GOOGLE_MAPS_API_KEY}&libraries=geometry&callback=initGoogleMap`;
//     script.async = true;
//     script.defer = true;
//     script.onerror = function() {
//         console.error('Failed to load Google Maps API');
//         showError('Failed to load Google Maps. Please check your internet connection and API key.');
//     };
//     document.head.appendChild(script);
    
//     // Add event listener for driver name input
//     const driverNameInput = document.getElementById('driverName');
//     if (driverNameInput) {
//         driverNameInput.addEventListener('keypress', function(e) {
//             if (e.key === 'Enter') {
//                 calculateRoute();
//             }
//         });
//     }
// });

// static/js/google-maps-driver.js - Complete working version// static/js/google-maps-driver.js - Complete working version with coordinate validation
let map;
let directionsService;
let directionsRenderer;
let currentRoute = null;
let markers = [];
let routeCalculated = false;
let mapInitialized = false;
let optimizedOrders = [];

// Your Google Maps API Key
const GOOGLE_MAPS_API_KEY = 'AIzaSyC6gLmIpsEXYjrQksZyevvN66YHJDzS7K8';
// shwaikh industrial coordinates
const DEPOT_LOCATION = { lat: 29.3200843, lng: 47.9430805 };

function initGoogleMap() {
    // Check if Google Maps API is loaded
    if (typeof google === 'undefined') {
        console.error('Google Maps API not loaded');
        showError('Google Maps failed to load. Please refresh the page.');
        return;
    }

    try {
        // Check if map container exists
        const mapContainer = document.getElementById('googleMap');
        if (!mapContainer) {
            console.error('Map container not found');
            return;
        }

        // Initialize map centered on Kuwait depot
        map = new google.maps.Map(mapContainer, {
            zoom: 12,
            center: DEPOT_LOCATION,
            mapTypeControl: true,
            streetViewControl: true,
            fullscreenControl: true,
            zoomControl: true
        });

        directionsService = new google.maps.DirectionsService();
        directionsRenderer = new google.maps.DirectionsRenderer({
            map: map,
            panel: document.getElementById('directionsPanel'),
            suppressMarkers: false,
            preserveViewport: false
        });

        // Add depot marker
        new google.maps.Marker({
            position: DEPOT_LOCATION,
            map: map,
            title: 'Depot - Start & End Point',
            icon: {
                url: 'http://maps.google.com/mapfiles/ms/icons/red-dot.png',
                scaledSize: new google.maps.Size(32, 32)
            }
        });

        mapInitialized = true;
        console.log('Google Maps initialized successfully with Kuwait location');
        
    } catch (error) {
        console.error('Error initializing Google Maps:', error);
        showError('Error initializing Google Maps: ' + error.message);
    }
}

async function calculateRoute() {
    const driverName = document.getElementById('driverName').value;
    const travelMode = document.getElementById('travelMode').value;

    if (!driverName) {
        showError('Please enter your driver name first');
        return;
    }

    if (!isMapInitialized()) {
        showError('Google Maps is still loading. Please wait...');
        return;
    }

    showLoading('Calculating optimized route...');

    try {
        // Load driver orders
        const response = await fetch(`/api/driver-orders/${driverName}`);
        const data = await response.json();

        if (!data.orders || data.orders.length === 0) {
            hideLoading();
            showError('No orders found for this driver');
            return;
        }

        console.log(`Found ${data.orders.length} orders for driver: ${driverName}`);

        // COORDINATE VALIDATION: Filter out orders with invalid coordinates
        const validOrders = data.orders.filter(order => {
            const hasValidCoords = order.Latitude && order.Longitude && 
                                 !isNaN(order.Latitude) && !isNaN(order.Longitude);
            if (!hasValidCoords) {
                console.warn(`Order ${order.OrderID} skipped - invalid coordinates:`, order.Latitude, order.Longitude);
            }
            return hasValidCoords;
        });

        const invalidOrderCount = data.orders.length - validOrders.length;
        if (invalidOrderCount > 0) {
            showWarning(`${invalidOrderCount} orders skipped due to missing or invalid coordinates`);
        }

        if (validOrders.length === 0) {
            hideLoading();
            showError('No orders with valid coordinates found for this driver');
            return;
        }

        console.log(`Using ${validOrders.length} orders with valid coordinates`);

        // Prepare waypoints only from valid orders
        const waypoints = validOrders.map(order => ({
            location: new google.maps.LatLng(order.Latitude, order.Longitude),
            stopover: true
        }));

        const request = {
            origin: DEPOT_LOCATION,
            destination: DEPOT_LOCATION,
            waypoints: waypoints,
            travelMode: google.maps.TravelMode[travelMode],
            optimizeWaypoints: true,
            provideRouteAlternatives: false
        };

        directionsService.route(request, (result, status) => {
            hideLoading();
            
            if (status === 'OK') {
                directionsRenderer.setDirections(result);
                currentRoute = result;
                routeCalculated = true;
                
                // Store optimized orders sequence - PASS validOrders as parameter
                optimizedOrders = getOptimizedOrdersSequence(result, data.orders, validOrders);
                
                // Display route information
                displayRouteInfo(result);
                
                // Update visit sequence with navigation buttons
                updateVisitSequenceWithNavigation(optimizedOrders, invalidOrderCount);
                
                showSuccess(`Route calculated successfully! ${invalidOrderCount > 0 ? `(${invalidOrderCount} orders skipped)` : ''}`);
                
            } else {
                handleRouteError(status);
            }
        });

    } catch (error) {
        hideLoading();
        console.error('Error calculating route:', error);
        showError('Error calculating route: ' + error.message);
    }
}

// FIXED: Proper mapping between Google's waypoints and original orders
function getOptimizedOrdersSequence(routeResult, originalOrders, validOrders) {
    const route = routeResult.routes[0];
    const waypointOrder = route.waypoint_order || [];
    const optimizedSequence = [];

    console.log('Waypoint order from Google:', waypointOrder);
    console.log('Valid orders count:', validOrders.length);
    console.log('Original orders count:', originalOrders.length);

    // Map optimized waypoints back to ORIGINAL orders using validOrders as reference
    waypointOrder.forEach((waypointIndex, sequenceNumber) => {
        if (waypointIndex < validOrders.length) {
            const validOrder = validOrders[waypointIndex];
            
            // Find the corresponding order in original orders by OrderID
            const originalOrder = originalOrders.find(order => 
                order.OrderID === validOrder.OrderID
            );
            
            if (originalOrder) {
                optimizedSequence.push({
                    ...originalOrder,
                    sequence: sequenceNumber + 1,
                    hasValidCoords: true
                });
                console.log(`Mapped waypoint ${waypointIndex} to order ${originalOrder.OrderID}`);
            } else {
                console.warn(`Could not find original order for valid order:`, validOrder);
            }
        } else {
            console.warn(`Waypoint index ${waypointIndex} out of bounds for valid orders array`);
        }
    });

    // Add orders with invalid coordinates at the end (if any)
    const ordersWithInvalidCoords = originalOrders.filter(originalOrder => 
        !validOrders.some(validOrder => validOrder.OrderID === originalOrder.OrderID)
    );
    
    ordersWithInvalidCoords.forEach((invalidOrder, index) => {
        optimizedSequence.push({
            ...invalidOrder,
            sequence: optimizedSequence.length + 1,
            hasValidCoords: false,
            isInvalid: true
        });
    });

    console.log('Final optimized sequence:', optimizedSequence.map(o => ({
        orderId: o.OrderID,
        sequence: o.sequence,
        hasValidCoords: o.hasValidCoords
    })));

    return optimizedSequence;
}

function updateVisitSequenceWithNavigation(orders, invalidOrderCount = 0) {
    let sequenceHTML = '<div class="card"><div class="card-body"><h6 class="card-title">Optimized Delivery Sequence</h6>';
    
    if (invalidOrderCount > 0) {
        sequenceHTML += `<div class="alert alert-warning mb-3">
            <i class="fas fa-exclamation-triangle"></i> 
            ${invalidOrderCount} orders skipped due to missing coordinates
        </div>`;
    }
    
    sequenceHTML += '<ol class="list-group list-group-numbered">';
    
    // Start with depot
    sequenceHTML += `<li class="list-group-item d-flex justify-content-between align-items-start">
        <div class="ms-2 me-auto">
            <div class="fw-bold text-primary">🚗 DEPOT - Start Journey</div>
            <small>Begin your delivery route</small>
        </div>
        <span class="badge bg-primary rounded-pill">Start</span>
    </li>`;
    
    // Add optimized order sequence with navigation buttons
    orders.forEach((order, index) => {
        const statusBadge = order.Status === 'delivered' ? 'bg-success' : 
                           order.Status === 'in_progress' ? 'bg-warning' : 'bg-secondary';
        const statusText = order.Status === 'delivered' ? 'Delivered' : 
                          order.Status === 'in_progress' ? 'In Progress' : 'Pending';
        
        const isInvalid = order.isInvalid || !order.hasValidCoords;
        const itemClass = isInvalid ? 'list-group-item-warning' : '';
        
        sequenceHTML += `
        <li class="list-group-item d-flex justify-content-between align-items-start ${itemClass}">
            <div class="ms-2 me-auto">
                <div class="fw-bold">${isInvalid ? '❌ ' : '📍 '}Stop ${order.sequence} - Order #${order.OrderID}</div>
                <div><strong>Customer:</strong> ${order.CustomerName}</div>
                <div><strong>Address:</strong> ${order.CustomerAddress || order.CustomerDetailedAddress}</div>
                <div><strong>Business:</strong> ${order.BusinessName}</div>
                <div class="mt-2">
                    <span class="badge ${statusBadge}">Status: ${statusText}</span>
                    ${isInvalid ? '<span class="badge bg-danger ms-1">Missing Coordinates</span>' : ''}
                </div>
                ${isInvalid ? '<div class="text-danger mt-1"><small><i class="fas fa-exclamation-circle"></i> Cannot navigate - address needs geocoding</small></div>' : ''}
            </div>
            <div class="d-flex flex-column gap-2">
                <span class="badge ${isInvalid ? 'bg-danger' : 'bg-success'} rounded-pill">${order.sequence}</span>
                ${!isInvalid ? `
                <button class="btn btn-sm btn-outline-primary" onclick="navigateToOrder(${order.Latitude}, ${order.Longitude}, '${order.CustomerName.replace(/'/g, "\\'")}')">
                    <i class="fas fa-map-marker-alt"></i> Navigate
                </button>
                <button class="btn btn-sm btn-outline-success" onclick="markOrderInProgress('${order.OrderID}')">
                    <i class="fas fa-play"></i> Start
                </button>
                <button class="btn btn-sm btn-outline-warning" onclick="markOrderDelivered('${order.OrderID}')">
                    <i class="fas fa-check"></i> Complete
                </button>
                ` : `
                <button class="btn btn-sm btn-outline-secondary" disabled title="Cannot navigate - missing coordinates">
                    <i class="fas fa-map-marker-alt"></i> Navigate
                </button>
                <button class="btn btn-sm btn-outline-success" onclick="markOrderInProgress('${order.OrderID}')">
                    <i class="fas fa-play"></i> Start
                </button>
                <button class="btn btn-sm btn-outline-warning" onclick="markOrderDelivered('${order.OrderID}')">
                    <i class="fas fa-check"></i> Complete
                </button>
                `}
            </div>
        </li>`;
    });
    
    // End with depot return
    sequenceHTML += `<li class="list-group-item d-flex justify-content-between align-items-start">
        <div class="ms-2 me-auto">
            <div class="fw-bold text-success">✅ DEPOT - Return & Complete</div>
            <small>Route completed successfully</small>
        </div>
        <span class="badge bg-success rounded-pill">End</span>
    </li>`;
    
    sequenceHTML += '</ol></div></div>';
    document.getElementById('visitSequence').innerHTML = sequenceHTML;
}

// Individual order navigation function
function navigateToOrder(lat, lng, customerName) {
    // Use current location if available, otherwise use depot
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                const currentLat = position.coords.latitude;
                const currentLng = position.coords.longitude;
                const origin = `${currentLat},${currentLng}`;
                const destination = `${lat},${lng}`;
                
                const googleMapsUrl = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${destination}&travelmode=driving`;
                
                window.open(googleMapsUrl, '_blank');
                showSuccess(`Opening navigation to ${customerName} from your current location`);
            },
            (error) => {
                // Fallback to depot location
                const origin = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
                const destination = `${lat},${lng}`;
                
                const googleMapsUrl = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${destination}&travelmode=driving`;
                
                window.open(googleMapsUrl, '_blank');
                showSuccess(`Opening navigation to ${customerName} from depot`);
            }
        );
    } else {
        // Fallback to depot location
        const origin = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
        const destination = `${lat},${lng}`;
        
        const googleMapsUrl = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${destination}&travelmode=driving`;
        
        window.open(googleMapsUrl, '_blank');
        showSuccess(`Opening navigation to ${customerName}`);
    }
}

// Navigate to next order in sequence
function navigateToNextOrder() {
    if (optimizedOrders.length === 0) {
        showError('No optimized route found. Please calculate a route first.');
        return;
    }

    // Find the first order that's not delivered and has valid coordinates
    const nextOrder = optimizedOrders.find(order => 
        order.Status !== 'delivered' && order.Status !== 'in_progress' && order.hasValidCoords && !order.isInvalid
    );

    if (nextOrder) {
        navigateToOrder(nextOrder.Latitude, nextOrder.Longitude, nextOrder.CustomerName);
        // Auto-mark as in progress when navigating
        markOrderInProgress(nextOrder.OrderID);
    } else {
        // Check if there are any invalid orders left
        const invalidOrdersLeft = optimizedOrders.find(order => 
            order.Status !== 'delivered' && order.isInvalid
        );
        
        if (invalidOrdersLeft) {
            showError('Next order has missing coordinates and cannot be navigated to.');
        } else {
            showSuccess('All orders completed! 🎉');
        }
    }
}

// Smart navigation - automatically goes to next order
function startSmartNavigation() {
    if (optimizedOrders.length === 0) {
        showError('No optimized route found. Please calculate a route first.');
        return;
    }

    navigateToNextOrder();
}

// Mark order as in progress
async function markOrderInProgress(orderId) {
    try {
        const driverName = document.getElementById('driverName').value;
        if (!driverName) {
            showError('Please enter your driver name first');
            return;
        }

        const response = await fetch('/api/update-delivery-status', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `order_id=${orderId}&status=in_progress&driver_id=${driverName}&notes=Delivery in progress`
        });

        const data = await response.json();
        
        if (data.success) {
            showSuccess(`Order ${orderId} marked as in progress`);
            // Refresh the display
            if (document.getElementById('driverName').value) {
                loadDriverOrders();
                // Recalculate route to update sequence
                calculateRoute();
            }
        } else {
            showError(data.error || 'Failed to update order status');
        }
    } catch (error) {
        console.error('Error updating order status:', error);
        showError('Error updating order status: ' + error.message);
    }
}

// Mark order as delivered
async function markOrderDelivered(orderId) {
    try {
        const driverName = document.getElementById('driverName').value;
        if (!driverName) {
            showError('Please enter your driver name first');
            return;
        }

        const response = await fetch('/api/update-delivery-status', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `order_id=${orderId}&status=delivered&driver_id=${driverName}&notes=Delivery completed successfully`
        });

        const data = await response.json();
        
        if (data.success) {
            showSuccess(`Order ${orderId} marked as delivered ✅`);
            // Refresh the display
            if (document.getElementById('driverName').value) {
                loadDriverOrders();
                // Recalculate route to update sequence
                calculateRoute();
            }
        } else {
            showError(data.error || 'Failed to update order status');
        }
    } catch (error) {
        console.error('Error updating order status:', error);
        showError('Error updating order status: ' + error.message);
    }
}

function displayRouteInfo(routeResult) {
    const route = routeResult.routes[0];
    let totalDistance = 0;
    let totalDuration = 0;
    let legs = route.legs;

    legs.forEach(leg => {
        totalDistance += leg.distance.value;
        totalDuration += leg.duration.value;
    });

    const distanceKm = (totalDistance / 1000).toFixed(1);
    const durationMins = Math.ceil(totalDuration / 60);

    document.getElementById('totalDistance').textContent = distanceKm + ' km';
    document.getElementById('totalDuration').textContent = durationMins + ' mins';
    document.getElementById('totalStops').textContent = (legs.length - 1) + ' stops';
    document.getElementById('routeInfo').style.display = 'block';

    // Update route summary
    document.getElementById('routeSummary').innerHTML = `
        <div class="alert alert-success">
            <strong>Route Summary:</strong> ${distanceKm} km • ${durationMins} mins • ${legs.length - 1} deliveries
            <br><small>Optimized sequence calculated by Google Maps</small>
        </div>
    `;
}

function handleRouteError(status) {
    switch(status) {
        case 'ZERO_RESULTS':
            showError('No route found. Please check if all addresses are valid.');
            break;
        case 'OVER_QUERY_LIMIT':
            showError('Google Maps API quota exceeded. Please try again later.');
            break;
        case 'REQUEST_DENIED':
            showError('Google Maps API request denied. Please check your API key configuration.');
            break;
        case 'INVALID_REQUEST':
            showError('Invalid request. Please check your input parameters.');
            break;
        case 'UNKNOWN_ERROR':
            showError('Unknown error occurred. Please try again.');
            break;
        default:
            showError('Could not calculate route: ' + status);
    }
}

function startNavigation() {
    if (!currentRoute || !routeCalculated) {
        showError('Please calculate a route first');
        return;
    }
    
    try {
        const route = currentRoute.routes[0];
        const waypointOrder = route.waypoint_order || [];
        
        // Build waypoints string for Google Maps URL
        let waypointsParam = '';
        if (waypointOrder.length > 0) {
            const waypoints = waypointOrder.map(index => {
                const leg = route.legs[index + 1];
                if (leg) {
                    return `${leg.end_location.lat()},${leg.end_location.lng()}`;
                }
                return '';
            }).filter(wp => wp !== '');
            
            waypointsParam = waypoints.join('|');
        }
        
        const origin = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
        const destination = `${DEPOT_LOCATION.lat},${DEPOT_LOCATION.lng}`;
        
        const travelMode = document.getElementById('travelMode').value.toLowerCase();
        
        let googleMapsUrl = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${destination}`;
        
        if (waypointsParam) {
            googleMapsUrl += `&waypoints=${waypointsParam}`;
        }
        
        googleMapsUrl += `&travelmode=${travelMode}`;
        
        // Open in new tab
        window.open(googleMapsUrl, '_blank');
        
        showSuccess('Opening complete route in Google Maps...');
        
    } catch (error) {
        console.error('Error starting navigation:', error);
        showError('Error starting navigation: ' + error.message);
    }
}

function refreshRoute() {
    if (!isMapInitialized()) {
        showError('Google Maps is not ready. Please wait for initialization.');
        return;
    }
    
    if (document.getElementById('driverName').value) {
        calculateRoute();
    } else {
        showError('Please enter your driver name first');
    }
}

function recalculateRoute() {
    refreshRoute();
}

function isMapInitialized() {
    return mapInitialized && map && document.getElementById('googleMap');
}

function showLoading(message = 'Loading...') {
    let loadingDiv = document.getElementById('loadingIndicator');
    if (!loadingDiv) {
        loadingDiv = document.createElement('div');
        loadingDiv.id = 'loadingIndicator';
        loadingDiv.className = 'alert alert-info text-center';
        loadingDiv.innerHTML = `<div class="spinner-border spinner-border-sm me-2" role="status"></div>${message}`;
        loadingDiv.style.position = 'fixed';
        loadingDiv.style.top = '20px';
        loadingDiv.style.right = '20px';
        loadingDiv.style.zIndex = '1000';
        document.body.appendChild(loadingDiv);
    } else {
        loadingDiv.innerHTML = `<div class="spinner-border spinner-border-sm me-2" role="status"></div>${message}`;
        loadingDiv.style.display = 'block';
    }
}

function hideLoading() {
    const loadingDiv = document.getElementById('loadingIndicator');
    if (loadingDiv) {
        loadingDiv.style.display = 'none';
    }
}

function showError(message) {
    hideMessages();
    
    const errorDiv = document.createElement('div');
    errorDiv.className = 'alert alert-danger alert-dismissible fade show';
    errorDiv.innerHTML = `
        <strong>Error:</strong> ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const mapCard = document.querySelector('#googleMap').closest('.card-body');
    mapCard.insertBefore(errorDiv, mapCard.firstChild);
    
    setTimeout(() => {
        if (errorDiv.parentNode) {
            errorDiv.remove();
        }
    }, 5000);
}

function showWarning(message) {
    hideMessages();
    
    const warningDiv = document.createElement('div');
    warningDiv.className = 'alert alert-warning alert-dismissible fade show';
    warningDiv.innerHTML = `
        <strong>Warning:</strong> ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const mapCard = document.querySelector('#googleMap').closest('.card-body');
    mapCard.insertBefore(warningDiv, mapCard.firstChild);
    
    setTimeout(() => {
        if (warningDiv.parentNode) {
            warningDiv.remove();
        }
    }, 5000);
}

function showSuccess(message) {
    hideMessages();
    
    const successDiv = document.createElement('div');
    successDiv.className = 'alert alert-success alert-dismissible fade show';
    successDiv.innerHTML = `
        <strong>Success:</strong> ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const mapCard = document.querySelector('#googleMap').closest('.card-body');
    mapCard.insertBefore(successDiv, mapCard.firstChild);
    
    setTimeout(() => {
        if (successDiv.parentNode) {
            successDiv.remove();
        }
    }, 3000);
}

function hideMessages() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        if (alert.id !== 'loadingIndicator' && alert.parentNode) {
            alert.remove();
        }
    });
}

// Initialize map when page loads
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initializing Google Maps with Kuwait location...');
    
    // Load Google Maps API with your hardcoded API key
    const script = document.createElement('script');
    script.src = `https://maps.googleapis.com/maps/api/js?key=${GOOGLE_MAPS_API_KEY}&libraries=geometry&callback=initGoogleMap`;
    script.async = true;
    script.defer = true;
    script.onerror = function() {
        console.error('Failed to load Google Maps API');
        showError('Failed to load Google Maps. Please check your internet connection and API key.');
    };
    document.head.appendChild(script);
    
    // Add event listener for driver name input
    const driverNameInput = document.getElementById('driverName');
    if (driverNameInput) {
        driverNameInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                calculateRoute();
            }
        });
    }
});

// Make functions globally available
window.calculateRoute = calculateRoute;
window.startNavigation = startNavigation;
window.refreshRoute = refreshRoute;
window.updateRoute = refreshRoute;
window.recalculateRoute = recalculateRoute;
window.navigateToNextOrder = navigateToNextOrder;
window.startSmartNavigation = startSmartNavigation;
window.navigateToOrder = navigateToOrder;
window.markOrderInProgress = markOrderInProgress;
window.markOrderDelivered = markOrderDelivered;