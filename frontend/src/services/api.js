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
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("roadvision_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export default api;
