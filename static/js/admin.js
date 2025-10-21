// Admin dashboard functionality
let map;
let driverMarkers = {};

// Initialize map
function initMap() {
    map = L.map('map').setView([28.6139, 77.2090], 12);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);
    
    // Add depot marker
    L.marker([28.6139, 77.2090])
        .addTo(map)
        .bindPopup('<b>Depot/Warehouse</b><br>Starting and ending point for all routes')
        .openPopup();
}

// Load driver locations
async function loadDriverLocations() {
    try {
        const response = await fetch('/api/driver-locations');
        const locations = await response.json();
        
        // Clear existing markers
        Object.values(driverMarkers).forEach(marker => map.removeLayer(marker));
        driverMarkers = {};
        
        // Add new markers
        for (const [driverName, location] of Object.entries(locations)) {
            const marker = L.marker([location.lat, location.lng])
                .addTo(map)
                .bindPopup(`
                    <b>${driverName}</b><br>
                    Status: ${location.status}<br>
                    Last update: ${formatDateTime(location.timestamp)}
                `);
            
            // Add custom icon for drivers
            marker.setIcon(L.divIcon({
                className: 'driver-marker',
                html: `<div style="background-color: #28a745; color: white; padding: 5px; border-radius: 50%;">🚗</div>`,
                iconSize: [30, 30]
            }));
            
            driverMarkers[driverName] = marker;
        }
        
        updateDriverStatus(locations);
        updateStats();
    } catch (error) {
        console.error('Error loading driver locations:', error);
    }
}

function updateDriverStatus(locations) {
    const statusDiv = document.getElementById('driverStatus');
    
    if (Object.keys(locations).length === 0) {
        statusDiv.innerHTML = '<div class="alert alert-warning">No active drivers found.</div>';
        return;
    }
    
    let html = '<h6>Active Drivers:</h6><div class="row">';
    
    for (const [driverName, location] of Object.entries(locations)) {
        const timeAgo = getTimeAgo(location.timestamp);
        html += `
            <div class="col-md-4 mb-2">
                <div class="card">
                    <div class="card-body py-2">
                        <h6 class="card-title mb-1">${driverName}</h6>
                        <span class="badge bg-success">Online</span>
                        <small class="text-muted d-block">Updated: ${timeAgo}</small>
                    </div>
                </div>
            </div>
        `;
    }
    
    html += '</div>';
    statusDiv.innerHTML = html;
}

function getTimeAgo(timestamp) {
    const now = new Date();
    const updated = new Date(timestamp);
    const diffMs = now - updated;
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins === 1) return '1 minute ago';
    if (diffMins < 60) return `${diffMins} minutes ago`;
    
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours === 1) return '1 hour ago';
    return `${diffHours} hours ago`;
}

// Load all orders
async function loadAllOrders() {
    try {
        const response = await fetch('/api/all-orders');
        const data = await response.json();
        
        const ordersList = document.getElementById('ordersList');
        let html = '';
        
        if (data.orders.length === 0) {
            html = '<div class="alert alert-info">No orders found. Upload an orders file to get started.</div>';
        } else {
            html = `
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Order ID</th>
                                <th>Customer</th>
                                <th>Driver</th>
                                <th>Status</th>
                                <th>Business</th>
                            </tr>
                        </thead>
                        <tbody>
            `;
            
            data.orders.forEach(order => {
                let statusBadge = '';
                switch (order.Status) {
                    case 'delivered':
                        statusBadge = '<span class="badge bg-success">Delivered</span>';
                        break;
                    case 'in_progress':
                        statusBadge = '<span class="badge bg-warning">In Progress</span>';
                        break;
                    default:
                        statusBadge = '<span class="badge bg-secondary">Pending</span>';
                }
                
                html += `
                    <tr>
                        <td>${order.OrderID}</td>
                        <td>${order.CustomerName}</td>
                        <td>${order.Driver}</td>
                        <td>${statusBadge}</td>
                        <td>${order.BusinessName}</td>
                    </tr>
                `;
            });
            
            html += '</tbody></table></div>';
        }
        
        ordersList.innerHTML = html;
    } catch (error) {
        console.error('Error loading orders:', error);
        showAlert('Error loading orders: ' + error.message, 'danger');
    }
}

// Handle order upload
handleFormSubmit('uploadForm', async (e) => {
    const button = e.submitter;
    const originalText = showLoading(button);
    const resultDiv = document.getElementById('uploadResult');
    
    const formData = new FormData();
    const fileInput = document.getElementById('orderFile');
    const numDrivers = document.getElementById('numDrivers').value;
    const driverNames = document.getElementById('driverNames').value;
    const useGoogle = document.getElementById('useGoogle').checked;
    const apiKey = document.getElementById('apiKey').value;
    
    if (!fileInput.files[0]) {
        showAlert('Please select a file to upload', 'warning', resultDiv);
        hideLoading(button, originalText);
        return;
    }
    
    formData.append('file', fileInput.files[0]);
    formData.append('num_drivers', numDrivers);
    formData.append('driver_names', driverNames);
    formData.append('use_google', useGoogle);
    if (apiKey) formData.append('api_key', apiKey);
    
    try {
        const response = await fetch('/api/upload-orders', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            showAlert(`
                <strong>Success!</strong> ${result.message}<br>
                <strong>Drivers assigned:</strong> ${result.drivers_assigned.join(', ')}
            `, 'success', resultDiv);
            
            // Reload orders and stats
            loadAllOrders();
            updateStats();
        } else {
            showAlert(`<strong>Error:</strong> ${result.error}`, 'danger', resultDiv);
        }
    } catch (error) {
        showAlert(`<strong>Upload failed:</strong> ${error.message}`, 'danger', resultDiv);
    } finally {
        hideLoading(button, originalText);
    }
});

// Update stats
async function updateStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        document.getElementById('statsActiveDrivers').textContent = data.active_drivers;
        document.getElementById('statsTotalOrders').textContent = data.total_orders;
        document.getElementById('statsPendingOrders').textContent = data.pending_orders;
        document.getElementById('statsDeliveryRate').textContent = data.delivery_rate.toFixed(1) + '%';
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Refresh locations
function refreshLocations() {
    loadDriverLocations();
    showAlert('Locations refreshed successfully', 'success');
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('map')) {
        initMap();
        loadDriverLocations();
        loadAllOrders();
        updateStats();
        
        // Refresh locations every 30 seconds
        setInterval(loadDriverLocations, 30000);
        // Refresh stats every minute
        setInterval(updateStats, 60000);
    }
});