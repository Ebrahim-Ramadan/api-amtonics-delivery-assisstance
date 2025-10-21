// User management JavaScript

// Load all users
async function loadUsers() {
    try {
        const response = await fetch('/api/users');
        const data = await response.json();
        
        displayUsersList(data.users);
        populateUserDropdown(data.users);
        
    } catch (error) {
        console.error('Error loading users:', error);
        showAlert('Error loading users: ' + error.message, 'danger');
    }
}

// Display users in the table
function displayUsersList(users) {
    const usersList = document.getElementById('usersList');
    let html = '';
    
    if (users.length === 0) {
        html = '<div class="alert alert-info">No users found.</div>';
    } else {
        html = `
            <div class="table-responsive">
                <table class="table table-striped">
                    <thead>
                        <tr>
                            <th>Username</th>
                            <th>Name</th>
                            <th>Role</th>
                            <th>Status</th>
                            <th>Last Login</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        users.forEach(user => {
            const statusBadge = user.is_active ? 
                '<span class="badge bg-success">Active</span>' : 
                '<span class="badge bg-danger">Inactive</span>';
            
            const lastLogin = user.last_login ? 
                new Date(user.last_login).toLocaleDateString() : 'Never';
            
            html += `
                <tr>
                    <td>${user.username}</td>
                    <td>${user.full_name}</td>
                    <td>
                        <span class="badge bg-primary">${user.role}</span>
                        ${user.driver_id ? `<br><small>ID: ${user.driver_id}</small>` : ''}
                    </td>
                    <td>${statusBadge}</td>
                    <td>${lastLogin}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-warning" onclick="changeUserPassword(${user.id}, '${user.username}')" title="Change Password">
                            <i class="fas fa-key"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-info" onclick="editUser(${user.id})" title="Edit User">
                            <i class="fas fa-edit"></i>
                        </button>
                    </td>
                </tr>
            `;
        });
        
        html += '</tbody></table></div>';
    }
    
    usersList.innerHTML = html;
}

// Populate user dropdown for password change
function populateUserDropdown(users) {
    const dropdown = document.getElementById('changePasswordUser');
    let html = '<option value="">Select a user</option>';
    
    users.forEach(user => {
        html += `<option value="${user.id}">${user.username} (${user.full_name}) - ${user.role}</option>`;
    });
    
    dropdown.innerHTML = html;
}

// Change password for specific user
function changeUserPassword(userId, username) {
    document.getElementById('changePasswordUser').value = userId;
    document.getElementById('newPassword').focus();
    showAlert(`Ready to change password for: ${username}`, 'info');
}

// Add new user
handleFormSubmit('addUserForm', async (e) => {
    const button = e.submitter;
    const originalText = showLoading(button);
    const resultDiv = document.getElementById('addUserResult');
    
    const formData = new FormData();
    formData.append('username', document.getElementById('username').value);
    formData.append('password', document.getElementById('password').value);
    formData.append('role', document.getElementById('role').value);
    formData.append('full_name', document.getElementById('fullName').value);
    formData.append('email', document.getElementById('email').value);
    formData.append('phone', document.getElementById('phone').value);
    
    try {
        const response = await fetch('/api/register', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            showAlert(`User "${result.username}" created successfully!`, 'success', resultDiv);
            document.getElementById('addUserForm').reset();
            loadUsers(); // Refresh user list
        } else {
            showAlert('Error creating user: ' + result.error, 'danger', resultDiv);
        }
    } catch (error) {
        showAlert('Error creating user: ' + error.message, 'danger', resultDiv);
    } finally {
        hideLoading(button, originalText);
    }
});

// Change password form
handleFormSubmit('changePasswordForm', async (e) => {
    e.preventDefault();
    const button = e.submitter;
    const originalText = showLoading(button);
    const resultDiv = document.getElementById('changePasswordResult');
    
    const userId = document.getElementById('changePasswordUser').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    if (!userId) {
        showAlert('Please select a user', 'warning', resultDiv);
        hideLoading(button, originalText);
        return;
    }
    
    if (newPassword !== confirmPassword) {
        showAlert('Passwords do not match', 'warning', resultDiv);
        hideLoading(button, originalText);
        return;
    }
    
    if (newPassword.length < 6) {
        showAlert('Password must be at least 6 characters long', 'warning', resultDiv);
        hideLoading(button, originalText);
        return;
    }
    
    try {
        // Since we don't require old password for admin changes, we'll create a new endpoint
        const response = await fetch('/api/admin-change-password', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: new URLSearchParams({
                'user_id': userId,
                'new_password': newPassword
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showAlert('Password changed successfully!', 'success', resultDiv);
            document.getElementById('changePasswordForm').reset();
        } else {
            showAlert('Error changing password: ' + result.error, 'danger', resultDiv);
        }
    } catch (error) {
        showAlert('Error changing password: ' + error.message, 'danger', resultDiv);
    } finally {
        hideLoading(button, originalText);
    }
});

function editUser(userId) {
    showAlert('Edit user functionality would be implemented here. User ID: ' + userId, 'info');
}

// Load users on page load
document.addEventListener('DOMContentLoaded', loadUsers);