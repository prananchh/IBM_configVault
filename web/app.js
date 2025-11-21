// InfraDeck Frontend Application - Infrastructure Configuration Inventory Management

const API_URL = 'http://localhost:8000';
let authToken = localStorage.getItem('authToken') || null;
let currentUser = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
    setupEventListeners();
    checkAuth();
});

function initializeApp() {
    // Check if API URL is in localStorage
    const savedApiUrl = localStorage.getItem('apiUrl');
    if (savedApiUrl) {
        document.getElementById('apiUrl').value = savedApiUrl;
    }
}

function setupEventListeners() {
    // Login form
    document.getElementById('loginForm').addEventListener('submit', handleLogin);
    
    // Logout button
    document.getElementById('logoutBtn').addEventListener('click', handleLogout);
    
    // Tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.dataset.tab);
        });
    });
    
    // Refresh courses button
    document.getElementById('refreshCoursesBtn').addEventListener('click', loadCourses);
    
    // Search form
    document.getElementById('searchForm').addEventListener('submit', handleSearch);
    
    // Test connection button
    document.getElementById('testConnectionBtn').addEventListener('click', testConnection);
    
    // API URL change
    document.getElementById('apiUrl').addEventListener('change', (e) => {
        localStorage.setItem('apiUrl', e.target.value);
    });
}

function checkAuth() {
    if (authToken) {
        // Try to get user info to validate token
        getUserInfo();
    } else {
        showAuth();
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const messageEl = document.getElementById('loginMessage');
    
    try {
        const response = await fetch(`${getApiUrl()}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password }),
        });
        
        const data = await response.json();
        
        if (response.ok) {
            authToken = data.access_token;
            localStorage.setItem('authToken', authToken);
            messageEl.textContent = 'Login successful!';
            messageEl.className = 'message success';
            
            setTimeout(async () => {
                await getUserInfo();
                showMain();
            }, 500);
        } else {
            messageEl.textContent = data.detail || 'Login failed';
            messageEl.className = 'message error';
        }
    } catch (error) {
        messageEl.textContent = `Error: ${error.message}`;
        messageEl.className = 'message error';
    }
}

async function getUserInfo() {
    if (!authToken) return;
    
    try {
        const response = await fetch(`${getApiUrl()}/auth/me`, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        
        if (response.ok) {
            currentUser = await response.json();
            document.getElementById('userDisplay').textContent = 
                `Logged in as: ${currentUser.username}`;
            showMain();
        } else {
            // Token invalid
            handleLogout();
        }
    } catch (error) {
        console.error('Error getting user info:', error);
        handleLogout();
    }
}

function handleLogout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('authToken');
    showAuth();
}

function showAuth() {
    document.getElementById('authSection').style.display = 'block';
    document.getElementById('mainSection').style.display = 'none';
}

function showMain() {
    document.getElementById('authSection').style.display = 'none';
    document.getElementById('mainSection').style.display = 'block';
    loadCourses(); // Load courses on login
    testConnection(); // Test API connection
}

function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    
    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}Tab`).classList.add('active');
    
    // Load data for specific tabs
    if (tabName === 'courses') {
        loadCourses();
    }
}

async function loadCourses() {
    const coursesList = document.getElementById('coursesList');
    coursesList.innerHTML = '<div class="loading">Loading courses...</div>';
    
    try {
        const response = await fetch(`${getApiUrl()}/courses`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const courses = await response.json();
        
        if (courses.length === 0) {
            coursesList.innerHTML = '<div class="empty-state">No courses found. Create some courses using the CLI!</div>';
            return;
        }
        
        coursesList.innerHTML = courses.map(course => `
            <div class="course-card">
                <h3>${escapeHtml(course.title)}</h3>
                ${course.description ? `<p>${escapeHtml(course.description)}</p>` : ''}
                <p><strong>Modules:</strong> ${course.module_count}</p>
                <p><strong>Lessons:</strong> ${course.lesson_count}</p>
                ${course.tags ? `
                    <div class="tags">
                        ${course.tags.split(',').map(tag => 
                            `<span class="tag">${escapeHtml(tag.trim())}</span>`
                        ).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    } catch (error) {
        coursesList.innerHTML = `<div class="empty-state">Error loading courses: ${error.message}</div>`;
    }
}

async function handleSearch(e) {
    e.preventDefault();
    const query = document.getElementById('searchQuery').value;
    const searchResults = document.getElementById('searchResults');
    searchResults.innerHTML = '<div class="loading">Searching...</div>';
    
    try {
        const response = await fetch(`${getApiUrl()}/search?query=${encodeURIComponent(query)}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const results = await response.json();
        
        if (results.length === 0) {
            searchResults.innerHTML = '<div class="empty-state">No results found</div>';
            return;
        }
        
        searchResults.innerHTML = results.map(result => `
            <div class="search-result-item">
                <h3>${escapeHtml(result.title)}</h3>
                <div class="meta">
                    ${result.course_title ? `<strong>Course:</strong> ${escapeHtml(result.course_title)} | ` : ''}
                    ${result.module_title ? `<strong>Module:</strong> ${escapeHtml(result.module_title)}` : ''}
                </div>
                ${result.summary ? `<p class="summary">${escapeHtml(result.summary)}</p>` : ''}
                ${result.tags ? `
                    <div class="tags" style="margin-top: 10px;">
                        ${result.tags.split(',').map(tag => 
                            `<span class="tag">${escapeHtml(tag.trim())}</span>`
                        ).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    } catch (error) {
        searchResults.innerHTML = `<div class="empty-state">Error searching: ${error.message}</div>`;
    }
}

async function testConnection() {
    const apiUrl = getApiUrl();
    const statusDisplay = document.getElementById('apiStatus');
    statusDisplay.innerHTML = '<div class="loading">Testing connection...</div>';
    
    try {
        const response = await fetch(`${apiUrl}/health`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        statusDisplay.className = 'status-display success';
        statusDisplay.innerHTML = `
            <h3>✅ API Connection Successful</h3>
            <p><strong>Status:</strong> ${data.status}</p>
            <p><strong>Version:</strong> ${data.version}</p>
            <p><strong>Timestamp:</strong> ${new Date(data.timestamp * 1000).toLocaleString()}</p>
        `;
    } catch (error) {
        statusDisplay.className = 'status-display error';
        statusDisplay.innerHTML = `
            <h3>❌ API Connection Failed</h3>
            <p><strong>Error:</strong> ${error.message}</p>
            <p><strong>Make sure:</strong></p>
            <ul style="margin-left: 20px; margin-top: 10px;">
                <li>The API server is running on ${apiUrl}</li>
                <li>CORS is enabled (should be enabled by default)</li>
                <li>No firewall is blocking the connection</li>
            </ul>
        `;
    }
}

function getApiUrl() {
    return document.getElementById('apiUrl').value || API_URL;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

