/**
 * Portal Loader - Initializes the GEO Platform portal
 * Handles authentication, data loading, and UI initialization
 */

(function() {
  'use strict';

  // Configuration
  const API_BASE = 'http://localhost:8001';
  const STORAGE_KEY = 'token'; // Must match login.html
  const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes

  // State
  let authToken = null;
  let currentUser = null;
  let dataCache = {};

  /**
   * Initialize the portal
   */
  async function init() {
    try {
      // Check authentication using the correct key
      authToken = localStorage.getItem(STORAGE_KEY);
      
      if (!authToken || authToken.length < 10) {
        // No valid token — portal.html already handles redirect
        return;
      }

      // Verify token is still valid
      const user = await verifyAuth();
      if (!user) {
        localStorage.removeItem(STORAGE_KEY);
        // Do NOT redirect here — portal.html handles it
        return;
      }

      currentUser = user;

      // Load initial data
      await loadPortalData();

      // Setup event listeners
      setupEventListeners();

      // Start background sync
      startBackgroundSync();

    } catch (error) {
      console.error('Portal initialization failed:', error);
    }
  }

  /**
   * Verify authentication token
   */
  async function verifyAuth() {
    try {
      const response = await fetch(`${API_BASE}/api/users/me`, {
        headers: {
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        return null;
      }

      const data = await response.json();
      return data.ok ? data.user : null;
    } catch (error) {
      console.error('Auth verification failed:', error);
      return null;
    }
  }

  /**
   * Load portal data
   */
  async function loadPortalData() {
    try {
      const jobsResponse = await fetch(`${API_BASE}/api/jobs`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (jobsResponse.ok) {
        const jobsData = await jobsResponse.json();
        dataCache.jobs = jobsData.jobs || [];
      }

      const subResponse = await fetch(`${API_BASE}/api/subscription`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (subResponse.ok) {
        const subData = await subResponse.json();
        dataCache.subscription = subData.subscription;
        dataCache.usage = subData.usage;
      }

      window.dispatchEvent(new CustomEvent('portalDataLoaded', {
        detail: { data: dataCache, user: currentUser }
      }));
    } catch (error) {
      console.error('Failed to load portal data:', error);
    }
  }

  /**
   * Setup event listeners
   */
  function setupEventListeners() {
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', logout);

    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) refreshBtn.addEventListener('click', () => loadPortalData());

    // visibilitychange disabled — causes re-render on tab switch
    // document.addEventListener('visibilitychange', ...)
  }

  /**
   * Start background sync
   */
  function startBackgroundSync() {
    // Sync every 60 seconds — only data, never redirect
    setInterval(() => {
      if (!document.hidden && authToken) loadPortalData();
    }, 60000);
  }

  /**
   * Logout
   */
  function logout() {
    localStorage.removeItem(STORAGE_KEY);
    window.location.href = '/login.html';
  }

  /**
   * Show error message
   */
  function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-notification';
    errorDiv.textContent = message;
    errorDiv.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      background: #ef4444;
      color: white;
      padding: 16px;
      border-radius: 8px;
      z-index: 9999;
      max-width: 400px;
    `;
    document.body.appendChild(errorDiv);

    setTimeout(() => {
      errorDiv.remove();
    }, 5000);
  }

  /**
   * Export API for use in portal pages
   */
  window.GEOPortal = {
    getAuthToken: () => authToken,
    getCurrentUser: () => currentUser,
    getCache: () => dataCache,
    loadData: loadPortalData,
    logout: logout,
    fetch: async (endpoint, options = {}) => {
      const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: {
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json',
          ...options.headers
        }
      });
      return response.json();
    }
  };

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
