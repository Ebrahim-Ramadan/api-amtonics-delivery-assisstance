// Driver dashboard functionality
let routeMap;
let currentDriverName = '';
let currentOrders = [];

// Load driver orders (merged version)
async function loadDriverOrders() {
    currentDriverName = document.getElementById('driverName').value.trim();

    if (!currentDriverName) {
        showAlert('Please enter your driver name', 'warning');
        return;
    }

    showLoading('Loading your orders...');

    try {
        const response = await fetch(`/api/driver-orders/${currentDriverName}`);
        const data = await response.json();
        hideLoading();

        if (data.orders && data.orders.length > 0) {
            currentOrders = data.orders;

            displayOrders(currentOrders);
            displayVisitSequence(currentOrders);

            try {
                initRouteMap(currentOrders);
            } catch (mapError) {
                if (!mapError.message.includes('Map container')) {
                    console.error('Map initialization error:', mapError);
                }
            }

            showAlert(`Loaded ${currentOrders.length} orders for ${currentDriverName}`, 'success');
        } else {
            document.getElementById('ordersList').innerHTML = `
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle"></i>
                    No orders found for driver: ${currentDriverName}
                </div>
            `;
        }
    } catch (error) {
        hideLoading();
        console.error('Error loading orders:', error);
        if (!error.message.includes('Map container')) {
            showAlert('Error loading orders: ' + error.message, 'danger');
        }
    }
}

// Update order status (merged version)
async function updateOrderStatus(orderId, status) {
    if (!currentDriverName) {
        showAlert('Please enter your driver name first', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/update-delivery-status', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `order_id=${orderId}&status=${status}&driver_id=driver_${currentDriverName}&notes=Updated by driver`
        });

        const data = await response.json();

        if (data.success) {
            showAlert(`Order ${orderId} marked as ${status}`, 'success');
            loadDriverOrders();
        } else {
            showAlert(data.error || 'Failed to update order status', 'danger');
        }
    } catch (error) {
        console.error('Error updating order status:', error);
        if (!error.message.includes('Map container')) {
            showAlert('Error updating order status: ' + error.message, 'danger');
        }
    }
}


// Display orders list
function displayOrders(orders) {
    const ordersList = document.getElementById('ordersList');
    
    if (orders.length === 0) {
        ordersList.innerHTML = '<div class="alert alert-warning">No orders found for this driver.</div>';
        return;
    }
    
    let html = `
        <div class="d-flex justify-content-between align-items-center mb-3">
            <strong>Total: ${orders.length} orders</strong>
            <button class="btn btn-sm btn-outline-success" onclick="markAllComplete()">
                <i class="fas fa-check-double"></i> Mark All Complete
            </button>
        </div>
    `;
    
    orders.forEach((order, index) => {
        const isCompleted = order.Status === 'delivered';
        const orderClass = isCompleted ? 'order-item completed' : 'order-item';
        
        html += `
            <div class="${orderClass}" id="order-${order.OrderID}">
                <div class="d-flex justify-content-between align-items-start">
                    <div>
                        <h6 class="mb-1">
                            <span class="badge bg-primary">#${index + 1}</span>
                            Order ${order.OrderID}
                            ${isCompleted ? '<span class="badge bg-success ms-2"><i class="fas fa-check"></i> Delivered</span>' : ''}
                        </h6>
                        <p class="mb-1"><strong>${order.CustomerName}</strong></p>
                        <p class="mb-1 small text-muted">
                            <i class="fas fa-map-marker-alt"></i> ${order.CustomerDetailedAddress}
                        </p>
                        <p class="mb-1 small">
                            <i class="fas fa-phone"></i> ${order.CustomerPhone}
                        </p>
                        <p class="mb-1 small">
                            <i class="fas fa-building"></i> ${order.BusinessName}
                        </p>
                    </div>
                    <div>
                        ${!isCompleted ? `
                        <button class="btn btn-sm btn-success" onclick="updateOrderStatus('${order.OrderID}', 'delivered')">
                            <i class="fas fa-check"></i> Delivered
                        </button>
                        <button class="btn btn-sm btn-warning mt-1" onclick="updateOrderStatus('${order.OrderID}', 'in_progress')">
                            <i class="fas fa-truck"></i> In Progress
                        </button>
                        ` : ''}
                    </div>
                </div>
            </div>
        `;
    });
    
    ordersList.innerHTML = html;
}

// Display visit sequence
function displayVisitSequence(orders) {
    const sequenceDiv = document.getElementById('visitSequence');
    
    if (orders.length === 0) {
        sequenceDiv.innerHTML = '<div class="alert alert-info">No orders to display sequence.</div>';
        return;
    }
    
    let html = `
        <div class="visit-step depot current">
            <strong>1. 🏠 DEPOT</strong><br>
            <small>Start your journey from the warehouse</small>
        </div>
    `;
    
    orders.forEach((order, index) => {
        const isCompleted = order.Status === 'delivered';
        const stepClass = isCompleted ? 'visit-step order completed' : 'visit-step order';
        
        html += `
            <div class="${stepClass}" id="step-${order.OrderID}">
                <strong>${index + 2}. 📦 Order ${order.OrderID}</strong><br>
                <strong>Customer:</strong> ${order.CustomerName}<br>
                <strong>Address:</strong> ${order.CustomerDetailedAddress}<br>
                <strong>Phone:</strong> ${order.CustomerPhone}<br>
                <strong>Business:</strong> ${order.BusinessName}
                ${isCompleted ? '<br><span class="badge bg-success mt-1"><i class="fas fa-check"></i> Completed</span>' : ''}
            </div>
        `;
    });
    
    html += `
        <div class="visit-step depot">
            <strong>${orders.length + 2}. 🏠 DEPOT</strong><br>
            <small>Return to warehouse after completing deliveries</small>
        </div>
    `;
    
    sequenceDiv.innerHTML = html;
}

// Initialize route map
function initRouteMap(orders) {
    if (routeMap) {
        routeMap.remove();
    }
    
    routeMap = L.map('routeMap').setView([29.3200843, 47.9430805], 11);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(routeMap);
    
    // Add depot
    const depotMarker = L.marker([29.3200843, 47.9430805])
        .addTo(routeMap)
        .bindPopup('<b>Depot</b><br>Start and end point');
    
    // Add order markers and collect points for route
    const points = [[29.3200843, 47.9430805]];// Start with depot

    
    orders.forEach((order, index) => {
        const lat = order.Latitude || (28.6139 + (Math.random() - 0.5) * 0.1);
        const lng = order.Longitude || (77.2090 + (Math.random() - 0.5) * 0.1);
        
        const orderMarker = L.marker([lat, lng])
            .addTo(routeMap)
            .bindPopup(`
                <b>Order ${order.OrderID}</b><br>
                <b>Customer:</b> ${order.CustomerName}<br>
                <b>Address:</b> ${order.CustomerDetailedAddress}<br>
                <b>Stop #${index + 1}</b>
            `);
        
        // Add number label
        L.marker([lat + 0.0002, lng], {
            icon: L.divIcon({
                className: 'number-marker',
                html: `<div style="background: blue; color: white; border-radius: 50%; width: 20px; height: 20px; text-align: center; line-height: 20px; font-weight: bold;">${index + 1}</div>`,
                iconSize: [20, 20]
            })
        }).addTo(routeMap);
        
        points.push([lat, lng]);
    });
    
    points.push([29.3200843, 47.9430805]); // Return to depot
    
    // Add route line
    L.polyline(points, {
        color: 'blue',
        weight: 4,
        opacity: 0.7,
        dashArray: '10, 10'
    }).addTo(routeMap);
    
    // Fit map to show all points
    routeMap.fitBounds(points);
}

// Location sharing
// static/js/driver.js - Fix location sharing
async function shareLocation() {
    const driverName = document.getElementById('driverName').value;
    if (!driverName) {
        showError('Please enter your driver name first');
        return;
    }

    if (!navigator.geolocation) {
        showError('Geolocation is not supported by this browser');
        return;
    }

    showLoading('Getting your location...');

    navigator.geolocation.getCurrentPosition(
        async (position) => {
            const lat = position.coords.latitude;
            const lng = position.coords.longitude;
            
            try {
                // Use driver name as driver_id for simplicity, or get from user session
                const driverId = `driver_${driverName}`;
                
                const response = await fetch('/api/update-location', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                    body: `driver_id=${driverId}&driver_name=${driverName}&lat=${lat}&lng=${lng}`
                });

                const data = await response.json();
                hideLoading();
                
                if (data.success) {
                    showSuccess('Location shared successfully!');
                    document.getElementById('locationStatus').innerHTML = `
                        <div class="alert alert-success">
                            <i class="fas fa-check-circle"></i> Location shared: ${lat.toFixed(6)}, ${lng.toFixed(6)}
                        </div>
                    `;
                } else {
                    showError('Failed to share location: ' + data.error);
                }
            } catch (error) {
                hideLoading();
                console.error('Error sharing location:', error);
                showError('Error sharing location: ' + error.message);
            }
        },
        (error) => {
            hideLoading();
            let errorMessage = 'Unable to get your location: ';
            switch(error.code) {
                case error.PERMISSION_DENIED:
                    errorMessage += 'Location access denied by user';
                    break;
                case error.POSITION_UNAVAILABLE:
                    errorMessage += 'Location information unavailable';
                    break;
                case error.TIMEOUT:
                    errorMessage += 'Location request timed out';
                    break;
                default:
                    errorMessage += 'Unknown error';
            }
            showError(errorMessage);
        },
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0
        }
    );
}

function updateLocation() {
    if (!currentDriverName) {
        showAlert('Please enter your driver name first', 'warning');
        return;
    }
    
    // Simulate location around depot
    const lat = 28.6139 + (Math.random() - 0.5) * 0.02;
    const lng = 77.2090 + (Math.random() - 0.5) * 0.02;
    
    const formData = new FormData();
    formData.append('driver_id', `driver_${currentDriverName}`);
    formData.append('driver_name', currentDriverName);
    formData.append('lat', lat);
    formData.append('lng', lng);
    
    fetch('/api/update-location', {
        method: 'POST',
        body: formData
    }).then(() => {
        showAlert('Location updated with simulated coordinates', 'info');
        document.getElementById('locationStatus').innerHTML = `
            <div class="alert alert-info">
                <strong>Simulated Location Active</strong><br>
                <small>Last updated: ${new Date().toLocaleTimeString()}</small>
            </div>
        `;
    });
}

function stopSharing() {
    document.getElementById('locationStatus').innerHTML = `
        <div class="alert alert-warning">
            <strong>Location Sharing Stopped</strong><br>
            <small>Your location is no longer being shared with dispatchers</small>
        </div>
    `;
    showAlert('Location sharing stopped', 'info');
}



// Mark all orders as complete
async function markAllComplete() {
    if (!currentDriverName || currentOrders.length === 0) {
        showAlert('No orders to mark as complete', 'warning');
        return;
    }
    
    if (!confirm(`Are you sure you want to mark all ${currentOrders.length} orders as delivered?`)) {
        return;
    }
    
    try {
        for (const order of currentOrders) {
            if (order.Status !== 'delivered') {
                const formData = new FormData();
                formData.append('order_id', order.OrderID);
                formData.append('status', 'delivered');
                formData.append('driver_id', `driver_${currentDriverName}`);
                
                await fetch('/api/update-delivery-status', {
                    method: 'POST',
                    body: formData
                });
            }
        }
        
        showAlert(`All ${currentOrders.length} orders marked as delivered`, 'success');
        loadDriverOrders();
    } catch (error) {
        showAlert('Error marking orders complete: ' + error.message, 'danger');
    }
}
// static/js/driver.js - Add error handling for order status updates


// Driver tools
function printRouteSheet() {
    if (currentOrders.length === 0) {
        showAlert('No orders to print', 'warning');
        return;
    }
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <html>
            <head>
                <title>Route Sheet - ${currentDriverName}</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 20px; }
                    .header { text-align: center; margin-bottom: 30px; }
                    .order { margin-bottom: 20px; padding: 10px; border: 1px solid #ccc; }
                    .completed { background-color: #f0fff0; }
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>Delivery Route Sheet</h1>
                    <h2>Driver: ${currentDriverName}</h2>
                    <p>Generated on: ${new Date().toLocaleString()}</p>
                </div>
                <div class="orders">
                    <div class="order">
                        <h3>1. DEPOT - Start Location</h3>
                    </div>
                    ${currentOrders.map((order, index) => `
                        <div class="order ${order.Status === 'delivered' ? 'completed' : ''}">
                            <h3>${index + 2}. Order ${order.OrderID} - ${order.CustomerName}</h3>
                            <p><strong>Address:</strong> ${order.CustomerDetailedAddress}</p>
                            <p><strong>Phone:</strong> ${order.CustomerPhone}</p>
                            <p><strong>Business:</strong> ${order.BusinessName}</p>
                            <p><strong>Status:</strong> ${order.Status === 'delivered' ? 'COMPLETED' : 'PENDING'}</p>
                        </div>
                    `).join('')}
                    <div class="order">
                        <h3>${currentOrders.length + 2}. DEPOT - Return Location</h3>
                    </div>
                </div>
            </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.print();
}

function contactDispatcher() {
    showAlert('Dispatcher contact feature would be implemented here. In a real system, this would call or message the dispatcher.', 'info');
}

// Auto-load orders if driver name is pre-filled
document.addEventListener('DOMContentLoaded', function() {
    const driverNameField = document.getElementById('driverName');
    if (driverNameField && driverNameField.value.trim()) {
        setTimeout(() => {
            loadDriverOrders();
        }, 1000);
    }
});