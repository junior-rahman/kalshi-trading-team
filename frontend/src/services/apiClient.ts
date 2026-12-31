/**
 * API Client with retry logic, request cancellation, and exponential backoff
 * Centralizes all HTTP communication with the backend
 */

const DEFAULT_TIMEOUT = 10000;
const MAX_RETRIES = 3;

interface RequestConfig {
  timeout?: number;
  retries?: number;
  signal?: AbortSignal;
}

interface ApiError extends Error {
  status?: number;
  code?: string;
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Create an API error with status code information
 */
const createApiError = (message: string, status?: number, code?: string): ApiError => {
  const error = new Error(message) as ApiError;
  error.status = status;
  error.code = code;
  return error;
};

/**
 * Make an HTTP request with automatic retries and timeout handling
 */
async function request<T>(
  url: string,
  options: RequestInit = {},
  config: RequestConfig = {}
): Promise<T> {
  const { timeout = DEFAULT_TIMEOUT, retries = MAX_RETRIES } = config;
  let lastError: Error | null = null;

  for (let attempt = 0; attempt < retries; attempt++) {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), timeout);

      // Merge user-provided signal with timeout controller
      if (config.signal) {
        config.signal.addEventListener('abort', () => controller.abort());
      }

      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
        credentials: 'include', // Always include cookies for session-based auth
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
      });

      clearTimeout(timeoutId);

      // Handle rate limiting with exponential backoff
      if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After');
        const delayMs = retryAfter ? parseInt(retryAfter, 10) * 1000 : 1000 * Math.pow(2, attempt);
        await sleep(delayMs);
        continue;
      }

      // Handle server errors with retry
      if (response.status >= 500 && attempt < retries - 1) {
        await sleep(1000 * (attempt + 1));
        continue;
      }

      if (!response.ok) {
        throw createApiError(`HTTP ${response.status}: ${response.statusText}`, response.status);
      }

      // Handle empty responses
      const contentType = response.headers.get('content-type');
      if (contentType?.includes('application/json')) {
        return (await response.json()) as T;
      }

      return undefined as T;
    } catch (error: any) {
      lastError = error;

      // Don't retry on client errors (4xx except 429)
      if (error.status && error.status >= 400 && error.status < 500) {
        throw error;
      }

      // Don't retry if aborted
      if (error.name === 'AbortError') {
        throw createApiError('Request cancelled', undefined, 'ABORTED');
      }

      // Wait before retrying (exponential backoff)
      if (attempt < retries - 1) {
        await sleep(1000 * Math.pow(2, attempt));
      }
    }
  }

  throw lastError || createApiError('Request failed after retries', undefined, 'MAX_RETRIES');
}

/**
 * API Client for all backend communication
 */
export const apiClient = {
  /**
   * GET request
   */
  async get<T>(url: string, config?: RequestConfig): Promise<T> {
    return request<T>(url, { method: 'GET' }, config);
  },

  /**
   * POST request
   */
  async post<T>(url: string, body: unknown, config?: RequestConfig): Promise<T> {
    return request<T>(
      url,
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
      config
    );
  },

  /**
   * PUT request
   */
  async put<T>(url: string, body: unknown, config?: RequestConfig): Promise<T> {
    return request<T>(
      url,
      {
        method: 'PUT',
        body: JSON.stringify(body),
      },
      config
    );
  },

  /**
   * DELETE request
   */
  async delete<T>(url: string, config?: RequestConfig): Promise<T> {
    return request<T>(url, { method: 'DELETE' }, config);
  },
};

/**
 * Create a cancellable request that can be aborted
 */
export const createCancellableRequest = <T>(
  requestFn: (signal: AbortSignal) => Promise<T>
): {
  promise: Promise<T>;
  cancel: () => void;
} => {
  const controller = new AbortController();

  return {
    promise: requestFn(controller.signal),
    cancel: () => controller.abort(),
  };
};

export default apiClient;
