import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({
  baseURL,
  timeout: 0,
  withCredentials: true,
});

let tokenResolver: (() => Promise<string | null>) | null = null;

export function setAuthTokenResolver(fn: () => Promise<string | null>) {
  tokenResolver = fn;
}

api.interceptors.request.use(async (config) => {
  if (tokenResolver) {
    const token = await tokenResolver();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export function extractApiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object" && "message" in detail) {
      return String((detail as { message: unknown }).message);
    }
    return err.message || "Request failed";
  }
  if (err instanceof Error) return err.message;
  return "An unexpected error occurred.";
}
