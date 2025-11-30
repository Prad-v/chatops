/** API client with typed Axios wrapper. */
import axios, { AxiosInstance, AxiosError } from 'axios';

// Get runtime config from window object (injected by config.js)
declare global {
  interface Window {
    APP_CONFIG?: {
      API_BASE_URL?: string;
      API_KEY?: string;
    };
  }
}

const getConfig = () => {
  // Try runtime config first (from config.js)
  if (window.APP_CONFIG) {
    // Use relative URL if API_BASE_URL is empty (nginx will proxy)
    const apiBaseUrl = window.APP_CONFIG.API_BASE_URL || '';
    return {
      apiBaseUrl: apiBaseUrl || '', // Empty string means use relative URLs
      apiKey: window.APP_CONFIG.API_KEY || 'test-api-key',
    };
  }
  // Fallback to build-time env vars
  const envApiBaseUrl = import.meta.env.VITE_API_BASE_URL;
  return {
    apiBaseUrl: envApiBaseUrl || '', // Empty string means use relative URLs
    apiKey: import.meta.env.VITE_API_KEY || 'test-api-key',
  };
};

const config = getConfig();
// Use relative URL if base URL is empty (nginx will proxy /api to backend)
const API_BASE_URL = config.apiBaseUrl || '';
const API_KEY = config.apiKey;

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': API_KEY,
      },
    });

    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => {
        return response;
      },
      (error: AxiosError) => {
        // Handle errors
        if (error.response) {
          // Server responded with error
          const message = (error.response.data as any)?.detail || error.message;
          console.error('API Error:', message);
        } else if (error.request) {
          // Request made but no response
          console.error('Network Error:', error.message);
        } else {
          // Something else happened
          console.error('Error:', error.message);
        }
        return Promise.reject(error);
      }
    );
  }

  get<T>(url: string, config?: any): Promise<T> {
    return this.client.get<T>(url, config).then((response) => response.data);
  }

  post<T>(url: string, data?: any, config?: any): Promise<T> {
    return this.client.post<T>(url, data, config).then((response) => response.data);
  }

  put<T>(url: string, data?: any, config?: any): Promise<T> {
    return this.client.put<T>(url, data, config).then((response) => response.data);
  }

  delete<T>(url: string, config?: any): Promise<T> {
    return this.client.delete<T>(url, config).then((response) => response.data);
  }
}

export const apiClient = new ApiClient();

