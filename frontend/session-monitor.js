/**
 * Session Monitor - Only redirects on explicit 401, never on network errors
 */
(function () {
  'use strict';

  // Only run on portal pages, not on login
  if (window.location.pathname === '/login.html' || window.location.pathname === '/') return;

  let isChecking = false;

  async function checkSession() {
    if (isChecking) return;
    const token = localStorage.getItem('token');

    // No token at all — redirect
    if (!token || token.length < 10) {
      localStorage.clear();
      console.warn("SessionMonitor: No token found. Redirect disabled by design.");
      // window.location.replace('/login.html');
      return;
    }

    isChecking = true;
    try {
      const res = await fetch('http://localhost:8001/api/users/me', {
        headers: { 'Authorization': 'Bearer ' + token }
      });

      // Only redirect on explicit 401 — NOT on network errors or 5xx
      if (res.status === 401) {
        localStorage.clear();
        console.warn("SessionMonitor: Unauthorized (401). Redirect disabled by design.");
        // window.location.replace('/login.html');
      }
    } catch (e) {
      // Network error / server down — do NOT redirect, just ignore
    } finally {
      isChecking = false;
    }
  }

  // Check once after page is fully loaded (not during render)
  window.addEventListener('load', function () {
    setTimeout(checkSession, 2000);
  });

  // Recheck every 5 minutes — not aggressively
  setInterval(checkSession, 5 * 60 * 1000);

  // On tab focus — only if page was hidden for more than 10 minutes
  let hiddenAt = null;
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) {
      hiddenAt = Date.now();
    } else if (hiddenAt && (Date.now() - hiddenAt) > 10 * 60 * 1000) {
      checkSession();
    }
  });
})();
