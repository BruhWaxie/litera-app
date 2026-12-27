/** Minimal fetch client for the Django session + CSRF API. */

function getCookie(name) {
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : "";
}

export async function ensureCsrf() {
  const existing = getCookie("csrftoken");
  if (existing) return existing;
  const res = await fetch("/api/auth/csrf/", { credentials: "include" });
  const data = await res.json().catch(() => ({}));
  return data.csrfToken || getCookie("csrftoken");
}

async function request(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };

  if (method !== "GET" && method !== "HEAD") {
    const token = await ensureCsrf();
    if (token) headers["X-CSRFToken"] = token;
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.detail || "Сталася помилка. Спробуйте ще раз.");
    err.status = res.status;
    err.code = data.code || "";
    err.errors = data.errors || {};
    throw err;
  }
  return data;
}

export function getSubjects() {
  return request("/api/subjects/");
}

export function getMe() {
  return request("/api/auth/me/");
}

export function loginUser({ email, password }) {
  return request("/api/auth/login/", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function registerStudent(payload) {
  return request("/api/auth/register/student/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function registerTeacher(payload) {
  return request("/api/auth/register/teacher/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logoutUser() {
  return request("/api/auth/logout/", {
    method: "POST",
    body: JSON.stringify({}),
  });
}
