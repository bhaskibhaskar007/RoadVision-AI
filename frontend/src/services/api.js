import axios from "axios";

const rawApiUrl = (
  import.meta.env.VITE_API_URL || "http://localhost:8000/api"
)
  .trim()
  .replace(/\/+$/, "");

export const API_URL = rawApiUrl.endsWith("/api")
  ? rawApiUrl
  : `${rawApiUrl}/api`;

export const SERVER_URL = API_URL.replace(/\/api$/, "");

/**
 * Extract a human-readable error message from FastAPI/Axios errors.
 */
export function getErrorMessage(error, fallback = "Request failed") {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => item?.msg || JSON.stringify(item))
      .join(", ");
  }

  if (error?.response?.status) {
    return `Server error (${error.response.status})`;
  }

  if (error?.message) {
    return `${error.message}. Please wait a few seconds if the server is waking up and try again.`;
  }

  return fallback;
}

/**
 * Convert backend result URLs into complete browser-accessible URLs.
 */
export function getMediaUrl(url) {
  if (!url) {
    return null;
  }

  if (url.startsWith("http://") || url.startsWith("https://")) {
    const localBackendPrefixes = [
      "http://localhost:8000",
      "http://127.0.0.1:8000",
      "http://0.0.0.0:8000",
    ];

    const localPrefix = localBackendPrefixes.find((prefix) =>
      url.startsWith(prefix)
    );

    if (localPrefix) {
      return SERVER_URL + url.slice(localPrefix.length);
    }

    return url;
  }

  if (url.startsWith("/")) {
    return SERVER_URL + url;
  }

  return `${SERVER_URL}/${url}`;
}

const api = axios.create({
  baseURL: API_URL,
  timeout: 120000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("roadvision_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error?.config?.url || "";
    const isAuthRequest =
      requestUrl.includes("/auth/login") ||
      requestUrl.includes("/auth/register");

    if (error?.response?.status === 401 && !isAuthRequest) {
      localStorage.removeItem("roadvision_token");
      window.dispatchEvent(new CustomEvent("roadvision:unauthorized"));
    }

    return Promise.reject(error);
  }
);

export default api;
