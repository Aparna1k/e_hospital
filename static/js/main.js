// static/js/main.js

/**
 * Global JavaScript utilities and listeners for the E-Hospitality application.
 * * NOTE: For security and best practices, form submission and complex API calls 
 * are often implemented in separate, dedicated scripts (e.g., in a dashboard block) 
 * but general utilities live here.
 */

// Function to get the CSRF token from the cookie
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            let cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Function to perform a generic authorized API request
async function apiRequest(url, method = 'GET', data = null) {
    const csrftoken = getCookie('csrftoken');
    const headers = {
        'X-CSRFToken': csrftoken,
        'Content-Type': 'application/json',
        // In a real JWT setup, you'd fetch the token and add:
        // 'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    };

    const config = {
        method: method,
        headers: headers,
    };

    if (data) {
        config.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(url, config);
        
        if (response.status === 204) {
             // Handle No Content response (e.g., successful DELETE)
             return true; 
        }

        const responseData = await response.json();

        if (!response.ok) {
            // Throw an error with the response message
            let errorMessage = responseData.detail || responseData.message || 'An API error occurred.';
            throw new Error(errorMessage);
        }

        return responseData;

    } catch (error) {
        console.error('API Request Failed:', error.message);
        throw error; // Re-throw the error for the calling function to handle
    }
}


// --- DOM Ready Logic ---
document.addEventListener('DOMContentLoaded', function() {
    
    // Example: Simple toast/alert dismissal logic
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        if (alert.classList.contains('alert-dismissible')) {
            setTimeout(() => {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }, 5000); // Auto-dismiss after 5 seconds
        }
    });

    // Add a simple active class to the sidebar based on URL if Django logic missed it
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.sidebar .nav-link');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
});