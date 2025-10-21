class BarcodeScanner {
    constructor() {
        this.isScanning = false;
        this.scanner = null;
        this.scannedOrders = [];
    }
    
    async initializeScanner() {
        // Check if browser supports camera access
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            console.warn('Camera access not supported in this browser');
            this.updateScanStatus('Camera not supported - use manual entry', 'warning');
            return false;
        }
        
        try {
            // Check if Quagga is available
            if (typeof Quagga === 'undefined') {
                console.warn('QuaggaJS not loaded');
                this.updateScanStatus('Scanner library not loaded - use manual entry', 'warning');
                return false;
            }
            
            await this.setupQuagga();
            this.updateScanStatus('Scanner ready - click "Start Camera Scanner"', 'success');
            return true;
        } catch (error) {
            console.error('Scanner initialization failed:', error);
            this.updateScanStatus('Scanner initialization failed - use manual entry', 'danger');
            return false;
        }
    }
    
    setupQuagga() {
        return new Promise((resolve, reject) => {
            Quagga.init({
                inputStream: {
                    name: "Live",
                    type: "LiveStream",
                    target: document.querySelector('#scanner-container'),
                    constraints: {
                        width: 640,
                        height: 480,
                        facingMode: "environment" // Use back camera
                    }
                },
                decoder: {
                    readers: [
                        "code_128_reader",
                        "ean_reader", 
                        "ean_8_reader",
                        "code_39_reader",
                        "upc_reader",
                        "upc_e_reader"
                    ]
                },
                locator: {
                    patchSize: "medium",
                    halfSample: true
                }
            }, (err) => {
                if (err) {
                    reject(err);
                    return;
                }
                resolve(Quagga);
            });
            
            Quagga.onDetected(this.onBarcodeDetected.bind(this));
        });
    }
    
    onBarcodeDetected(result) {
        if (this.isScanning) {
            const barcode = result.codeResult.code;
            console.log('Barcode detected:', barcode);
            this.stopScanning();
            this.processScannedBarcode(barcode);
        }
    }
    
    startScanning() {
        const driverName = document.getElementById('driverName')?.value;
        if (!driverName) {
            ErrorHandler.showError('Please enter your driver name first');
            return;
        }
        
        if (this.scanner && !this.isScanning) {
            this.scanner.start();
            this.isScanning = true;
            document.getElementById('scanner-container').style.display = 'block';
            this.updateScanStatus('Scanning... Point camera at barcode', 'info');
        }
    }
    
    stopScanning() {
        if (this.scanner && this.isScanning) {
            this.scanner.stop();
            this.isScanning = false;
            document.getElementById('scanner-container').style.display = 'none';
            this.updateScanStatus('Scanner stopped - ready for next scan', 'secondary');
        }
    }
    
    updateScanStatus(message, type = 'info') {
        const statusElement = document.getElementById('scan-status');
        statusElement.className = `alert alert-${type} text-center`;
        statusElement.textContent = message;
    }
    
    async processScannedBarcode(barcode) {
        const driverName = document.getElementById('driverName').value;
        if (!driverName) {
            ErrorHandler.showError('Please enter your driver name first');
            return;
        }
        
        this.updateScanStatus(`Processing barcode: ${barcode}...`, 'info');
        
        try {
            // Verify the barcode belongs to an order for this driver
            const response = await fetch(`/api/order-by-barcode/${barcode}`);
            const data = await response.json();
            
            if (!data.success) {
                this.updateScanStatus(`Error: ${data.error}`, 'danger');
                ErrorHandler.showError(data.error);
                return;
            }
            
            // Confirm pickup
            const confirmPickup = await this.confirmOrderPickup(barcode, driverName, data.order);
            return confirmPickup;
            
        } catch (error) {
            this.updateScanStatus('Scan failed - try again', 'danger');
            ErrorHandler.handleApiError(error, 'Barcode scan failed');
        }
    }
    
    async confirmOrderPickup(barcode, driverName, order) {
        try {
            const response = await fetch('/api/scan-pickup', {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: `barcode=${barcode}&driver_name=${driverName}`
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.updateScanStatus('✅ Order scanned successfully!', 'success');
                ErrorHandler.showSuccess(`Order picked up: ${order.CustomerName}`);
                this.displayScannedOrder(order);
                this.addToScannedHistory(order);
                return data;
            } else {
                this.updateScanStatus(`Error: ${data.error}`, 'danger');
                ErrorHandler.showError(data.error);
                return null;
            }
        } catch (error) {
            this.updateScanStatus('Pickup confirmation failed', 'danger');
            ErrorHandler.handleApiError(error, 'Pickup confirmation failed');
            return null;
        }
    }
    
    displayScannedOrder(order) {
        const scanResults = document.getElementById('scan-results');
        
        // Remove the initial placeholder if it exists
        const placeholder = scanResults.querySelector('.alert-secondary');
        if (placeholder) {
            placeholder.remove();
        }
        
        const orderElement = document.createElement('div');
        orderElement.className = 'scanned-order alert alert-success';
        orderElement.innerHTML = `
            <div class="d-flex justify-content-between align-items-start">
                <div>
                    <h6 class="mb-1">✅ ${order.CustomerName}</h6>
                    <p class="mb-1"><strong>Order:</strong> ${order.OrderID}</p>
                    <p class="mb-1"><strong>Address:</strong> ${order.CustomerDetailedAddress}</p>
                    <small>Scanned at: ${new Date().toLocaleTimeString()}</small>
                </div>
                <span class="badge bg-success">PICKED UP</span>
            </div>
        `;
        scanResults.insertBefore(orderElement, scanResults.firstChild);
        
        // Limit to showing last 5 scanned orders
        const allScanned = scanResults.querySelectorAll('.scanned-order');
        if (allScanned.length > 5) {
            allScanned[allScanned.length - 1].remove();
        }
    }
    
    addToScannedHistory(order) {
        this.scannedOrders.unshift({
            ...order,
            scanTime: new Date().toLocaleString()
        });
        
        // Keep only last 10 in memory
        if (this.scannedOrders.length > 10) {
            this.scannedOrders.pop();
        }
    }
    
    // Manual barcode entry fallback
    async manualBarcodeEntry() {
        const driverName = document.getElementById('driverName')?.value;
        if (!driverName) {
            ErrorHandler.showError('Please enter your driver name first');
            return;
        }
        
        const barcode = prompt('Enter barcode manually:');
        if (barcode && barcode.trim()) {
            await this.processScannedBarcode(barcode.trim());
        }
    }
}

// Initialize scanner when page loads
const barcodeScanner = new BarcodeScanner();

document.addEventListener('DOMContentLoaded', async function() {
    try {
        const initialized = await barcodeScanner.initializeScanner();
        if (initialized) {
            console.log('Barcode scanner ready');
        } else {
            console.log('Using manual barcode entry only');
        }
    } catch (error) {
        console.log('Barcode scanner not available, manual entry only');
    }
});