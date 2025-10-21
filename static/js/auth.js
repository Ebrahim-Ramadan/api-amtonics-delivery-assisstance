// Authentication JavaScript
handleFormSubmit('loginForm', async (e) => {
    const button = e.submitter;
    const originalText = showLoading(button);
    const resultDiv = document.getElementById('loginResult');
    
    const formData = new FormData();
    formData.append('username', document.getElementById('username').value);
    formData.append('password', document.getElementById('password').value);
    formData.append('role', document.getElementById('role').value);
    
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            showAlert('Login successful! Redirecting...', 'success', resultDiv);
            setTimeout(() => {
                window.location.href = result.user.role === 'admin' ? '/admin' : '/driver';
            }, 1000);
        } else {
            showAlert('Login failed: ' + (result.detail || 'Invalid credentials'), 'danger', resultDiv);
        }
    } catch (error) {
        showAlert('Login error: ' + error.message, 'danger', resultDiv);
    } finally {
        hideLoading(button, originalText);
    }
});

// Pre-fill username based on role selection
document.getElementById('role')?.addEventListener('change', function() {
    const usernameField = document.getElementById('username');
    if (this.value === 'admin') {
        usernameField.value = 'admin';
    } else {
        usernameField.value = 'driver1';
    }
});

// Set initial username based on URL parameter
const urlParams = new URLSearchParams(window.location.search);
const roleParam = urlParams.get('role');
if (roleParam) {
    const roleSelect = document.getElementById('role');
    if (roleSelect) {
        roleSelect.value = roleParam;
        roleSelect.dispatchEvent(new Event('change'));
    }
}