import axios from 'axios';
import useAuthStore from '../store/authStore';

// In Docker: Nginx proxies /api → Flask (relative URL works perfectly).
// In local dev without Docker: set VITE_API_URL=http://localhost:5000/api in frontend/.env.local
const API_BASE = import.meta.env.VITE_API_URL ?? '/api';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Request interceptor: attach token
client.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().accessToken;
    if (token && !config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handle token refresh
client.interceptors.response.use(
  (response) => {
    // Standardize our success responses if needed, but interceptors operate on raw axios res.
    return response.data; // assume we want the unwrapped data, but wait, typical axis usage returns the response object.
    // the user asked for consistent { success, data, error } backend.
  },
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const { refreshToken, logout, setTokens } = useAuthStore.getState();
      
      if (!refreshToken) {
        logout();
        return Promise.reject(error);
      }
      
      try {
        const res = await axios.post(`${API_BASE}/auth/refresh`, {}, {
          headers: { Authorization: `Bearer ${refreshToken}` }
        });
        const newToken = res.data.data.access_token;
        setTokens(newToken, refreshToken);
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        // Re-execute original request
        const retryRes = await axios(originalRequest);
        return retryRes.data;
      } catch (err) {
        logout();
        return Promise.reject(err);
      }
    }
    return Promise.reject(error);
  }
);

// Convenience wrapper so callers can use client.delete(url)
const wrappedClient = {
  get:    (url, config) => client.get(url, config),
  post:   (url, data, config) => client.post(url, data, config),
  put:    (url, data, config) => client.put(url, data, config),
  patch:  (url, data, config) => client.patch(url, data, config),
  delete: (url, config) => client.delete(url, config),
};

export default wrappedClient;

