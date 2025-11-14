// API Configuration
const API_BASE_URL = 'http://localhost:3000/api';

// Helper function to get auth token
function getAuthToken() {
    return localStorage.getItem('token');
}

// Helper function to get user data
function getUserData() {
    const userStr = localStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
}

// Helper function to set user data
function setUserData(user, token) {
    localStorage.setItem('user', JSON.stringify(user));
    localStorage.setItem('token', token);
}

// Helper function to clear user data
function clearUserData() {
    localStorage.removeItem('user');
    localStorage.removeItem('token');
}

// API Request helper
async function apiRequest(endpoint, options = {}) {
    const token = getAuthToken();
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };
    
    if (token && !endpoint.includes('/auth/')) {
        headers['Authorization'] = `Bearer ${token}`;
        console.log(`[API] Request to ${endpoint} with Authorization header`);
    } else {
        console.log(`[API] Request to ${endpoint} without Authorization header`);
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            headers
        });
        
        // Check if response is JSON
        const contentType = response.headers.get('content-type') || '';
        console.log(`[API] Response status: ${response.status}, content-type: ${contentType}`);
        
        // Clone response to read text multiple times if needed
        const responseClone = response.clone();
        let data;
        
        // Get response text first for debugging (only read once)
        const responseText = await response.text();
        console.log(`[API] Response text preview (first 500 chars): ${responseText.substring(0, 500)}`);
        
        if (!contentType.includes('application/json')) {
            // If not JSON, try to extract error message
            console.error('[API] Non-JSON response received:', {
                status: response.status,
                contentType: contentType,
                text: responseText.substring(0, 500)
            });
            
            // Try to extract error message from HTML or text
            let errorMessage = `Server returned non-JSON response. Status: ${response.status}`;
            
            // Try to find error message in HTML or text
            if (responseText) {
                const errorMatch = responseText.match(/<title>(.*?)<\/title>/i) || 
                                  responseText.match(/error["\']?\s*[:=]\s*["\']?([^"']+)/i) ||
                                  responseText.match(/(Bad Request|Not Found|Internal Server Error|400|404|500)/i) ||
                                  responseText.match(/{"error"[^}]*"detail"[^}]*}/i); // Try to find JSON error in text
                
                if (errorMatch) {
                    errorMessage = errorMatch[1] || errorMatch[0];
                } else if (responseText.length < 500) {
                    // If text is short, use it as error message
                    errorMessage = responseText.trim() || errorMessage;
                }
            }
            
            const error = new Error(errorMessage);
            error.status = response.status;
            error.url = endpoint;
            throw error;
        }
        
        // Try to parse as JSON
        if (!responseText || responseText.trim().length === 0) {
            console.error('[API] Empty response body');
            throw new Error(`Empty response from server. Status: ${response.status}`);
        }
        
        try {
            data = JSON.parse(responseText);
            console.log('[API] Successfully parsed JSON response');
        } catch (jsonError) {
            console.error('[API] Failed to parse JSON:', jsonError);
            console.error('[API] Response text that failed to parse:', responseText.substring(0, 500));
            
            // Try to extract error message from the text
            let errorDetail = 'Invalid JSON response';
            if (responseText) {
                // Try to find JSON-like structure
                const jsonMatch = responseText.match(/\{"error"[^}]*\}/i);
                if (jsonMatch) {
                    try {
                        const errorObj = JSON.parse(jsonMatch[0]);
                        errorDetail = errorObj.error || errorObj.detail || errorDetail;
                    } catch (e) {
                        // If can't parse JSON, use raw text
                        errorDetail = responseText.substring(0, 200);
                    }
                } else {
                    errorDetail = responseText.substring(0, 200);
                }
            }
            
            const error = new Error(`Failed to decode JSON object: ${errorDetail}`);
            error.status = response.status;
            error.url = endpoint;
            throw error;
        }
        
        if (!response.ok) {
            // Extract error message from response
            const errorMsg = data.error || data.detail || data.message || `Request failed with status ${response.status}`;
            // Create error object with detail
            const error = new Error(errorMsg);
            if (data.detail) {
                error.detail = data.detail;
            }
            if (data.error) {
                error.error = data.error;
            }
            if (data.requires_setup !== undefined) {
                error.requires_setup = data.requires_setup;
            }
            // Include status code for better error handling
            error.status = response.status;
            error.url = endpoint;
            throw error;
        }
        
        return data;
    } catch (error) {
        console.error('API Error:', error);
        if (error.message.includes('Unexpected token')) {
            throw new Error('Server returned invalid response. Please check if all services are running.');
        }
        throw error;
    }
}

// Auth API
const authAPI = {
    login: async (username, password) => {
        return await apiRequest('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
    },
    
    register: async (userData) => {
        return await apiRequest('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    }
};

// User API
const userAPI = {
    // Get current user profile
    getProfile: async () => {
        return await apiRequest('/user-service/users/profile');
    },
    
    // Update current user profile
    updateProfile: async (userData) => {
        return await apiRequest('/user-service/users/profile', {
            method: 'PUT',
            body: JSON.stringify(userData)
        });
    },
    
    // Get all users (admin only, or filtered by role)
    getAll: async (role = null) => {
        const url = role 
            ? `/user-service/users?role=${role}`
            : '/user-service/users';
        return await apiRequest(url);
    },
    
    // Get user by ID (admin or own profile)
    getById: async (id) => {
        return await apiRequest(`/user-service/users/${id}`);
    },
    
    // Create user (admin only)
    create: async (userData) => {
        return await apiRequest('/user-service/users', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    },
    
    // Update user by ID (admin or own profile)
    update: async (id, userData) => {
        return await apiRequest(`/user-service/users/${id}`, {
            method: 'PUT',
            body: JSON.stringify(userData)
        });
    },
    
    // Delete user (admin only)
    delete: async (id) => {
        return await apiRequest(`/user-service/users/${id}`, {
            method: 'DELETE'
        });
    }
};

// Restaurant API
const restaurantAPI = {
    getAll: async () => {
        // Restaurant endpoint is public, no auth needed
        return await apiRequest('/restaurant-service/restaurants');
    },
    
    getById: async (id) => {
        return await apiRequest(`/restaurant-service/restaurants/${id}`);
    }
};

// Menu API
const menuAPI = {
    getAll: async (restaurantId = null) => {
        const url = restaurantId 
            ? `/restaurant-service/menus?restaurant_id=${restaurantId}`
            : '/restaurant-service/menus';
        return await apiRequest(url);
    },
    
    getById: async (id) => {
        return await apiRequest(`/restaurant-service/menus/${id}`);
    }
};

// Order API
const orderAPI = {
    getAll: async (userId = null) => {
        const url = userId 
            ? `/order-service/orders?user_id=${userId}`
            : '/order-service/orders';
        return await apiRequest(url);
    },
    
    getById: async (id) => {
        return await apiRequest(`/order-service/orders/${id}`);
    },
    
    create: async (orderData) => {
        try {
            return await apiRequest('/order-service/orders', {
                method: 'POST',
                body: JSON.stringify(orderData)
            });
        } catch (error) {
            // Better error handling for service communication
            if (error.message.includes('unavailable') || error.message.includes('503')) {
                throw new Error('Order service is temporarily unavailable. Please try again in a moment.');
            }
            throw error;
        }
    },
    
    cancel: async (id) => {
        return await apiRequest(`/order-service/orders/${id}`, {
            method: 'DELETE'
        });
    }
};

// Payment API
const paymentAPI = {
    processPayment: async (orderId, paymentMethod = 'cash') => {
        try {
            const result = await apiRequest('/payment-service/payments/process', {
                method: 'POST',
                body: JSON.stringify({ order_id: orderId, payment_method: paymentMethod })
            });
            return result;
        } catch (error) {
            // Handle specific error cases
            if (error.message && error.message.includes('already paid')) {
                return { success: true, message: 'Payment already processed' };
            }
            throw error;
        }
    },
    
    getBills: async (orderId = null) => {
        const url = orderId 
            ? `/payment-service/bills?order_id=${orderId}`
            : '/payment-service/bills';
        return await apiRequest(url);
    }
};

// Delivery API
const deliveryAPI = {
    getByOrderId: async (orderId) => {
        return await apiRequest(`/delivery-service/deliveries?order_id=${orderId}`);
    },
    
    getAll: async () => {
        return await apiRequest('/delivery-service/deliveries');
    }
};

// Admin API
const adminAPI = {
    getAllOrders: async () => {
        return await apiRequest('/order-service/admin/orders');
    }
};

// Driver API
const driverAPI = {
    // Get driver profile
    getProfile: async (driverId) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/profile`);
    },
    
    // Update driver profile (setup or update)
    updateProfile: async (driverId, profileData) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/profile`, {
            method: 'PUT',
            body: JSON.stringify(profileData)
        });
    },
    getMyDeliveries: async (driverId) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/deliveries`);
    },
    
    getAvailableDeliveries: async (driverId) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/deliveries/available`);
    },
    
    takeDelivery: async (driverId, deliveryId) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/deliveries/${deliveryId}/take`, {
            method: 'POST'
        });
    },
    
    updateDeliveryStatus: async (driverId, deliveryId, status) => {
        return await apiRequest(`/delivery-service/drivers/${driverId}/deliveries/${deliveryId}/update-status`, {
            method: 'PUT',
            body: JSON.stringify({ status })
        });
    }
};

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        authAPI,
        userAPI,
        restaurantAPI,
        menuAPI,
        orderAPI,
        paymentAPI,
        deliveryAPI,
        adminAPI,
        driverAPI,
        getAuthToken,
        getUserData,
        setUserData,
        clearUserData
    };
}

