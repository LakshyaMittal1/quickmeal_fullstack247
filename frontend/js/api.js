// ─── Base Config ─────────────────────────────────────────────────────────────
const BASE_URL = "http://localhost:8000";

// ─── Session Helpers ─────────────────────────────────────────────────────────

function saveSession(user) {
  localStorage.setItem("qm_user", JSON.stringify(user));
}

function getSession() {
  const s = localStorage.getItem("qm_user");
  return s ? JSON.parse(s) : null;
}

function clearSession() {
  localStorage.removeItem("qm_user");
}

function requireLogin(allowedRoles) {
  const user = getSession();
  if (!user) { window.location.href = "/index.html"; return null; }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    alert("Access denied for your role.");
    window.location.href = "/index.html";
    return null;
  }
  return user;
}

function redirectByRole(role) {
  const map = {
    admin:      "pages/admin.html",
    restaurant: "pages/restaurant.html",
    customer:   "pages/customer.html",
    delivery:   "pages/delivery.html",
    care:       "pages/care.html",
  };
  window.location.href = map[role] || "index.html";
}

// ─── Core API Fetch ──────────────────────────────────────────────────────────

async function apiFetch(method, path, body = null, authUser = null) {
  const headers = { "Content-Type": "application/json" };
  if (authUser && authUser.user_id) {
    headers["x-user-id"] = String(authUser.user_id);
  }

  const options = { method, headers };
  if (body && method !== "GET") options.body = JSON.stringify(body);

  const res = await fetch(BASE_URL + path, options);
  if (res.status === 204) return { ok: true };

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.detail || "Something went wrong";
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return data;
}

async function apiFormFetch(method, path, formData, authUser) {
  const headers = {};
  if (authUser && authUser.user_id) headers["x-user-id"] = String(authUser.user_id);
  const res = await fetch(BASE_URL + path, { method, headers, body: formData });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.detail || "Something went wrong";
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return data;
}

// ─── Auth Calls ──────────────────────────────────────────────────────────────

async function apiLogin(email, password) {
  return apiFetch("POST", "/api/auth/login", { email, password });
}

async function apiSignup(payload) {
  return apiFetch("POST", "/api/auth/register", payload);  // backend uses /register not /signup
}

// ─── Toast ───────────────────────────────────────────────────────────────────

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const toast = document.createElement("div");
  toast.className = `toast-msg toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.classList.add("show"), 10);
  setTimeout(() => { toast.classList.remove("show"); setTimeout(() => toast.remove(), 400); }, 3000);
}

function showSpinner(id) { const el = document.getElementById(id); if (el) el.style.display = "flex"; }
function hideSpinner(id) { const el = document.getElementById(id); if (el) el.style.display = "none"; }

function formatCurrency(amount) { return "₹" + parseFloat(amount).toFixed(2); }
function formatStatus(status) { return status.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()); }
function statusBadgeClass(status) {
  const map = {
    placed:"badge-warning", confirmed:"badge-info", preparing:"badge-primary",
    out_for_delivery:"badge-purple", delivered:"badge-success", cancelled:"badge-danger",
    open:"badge-warning", in_progress:"badge-info", resolved:"badge-success",
  };
  return map[status] || "badge-secondary";
}
