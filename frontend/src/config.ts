import { SHARED_CONFIG } from '@shared/config';

// Engine API URL — single source of truth for all hooks
export const ENGINE_URL = import.meta.env.VITE_ENGINE_URL || 'http://localhost:3002';

// API Configuration for Frontend (Public/Exposed values only)
export const CONFIG = {
  ...SHARED_CONFIG,

  // Scout / Analyst
  GROQ_API_KEY: import.meta.env.VITE_GROQ_API_KEY || '',
  GEMINI_API_KEY: import.meta.env.VITE_GEMINI_API_KEY || '',

  // Historian
  SUPABASE_URL: import.meta.env.VITE_SUPABASE_URL || '',
  SUPABASE_KEY: import.meta.env.VITE_SUPABASE_KEY || '',

  // Kalshi Environments
  KALSHI: {
    ...SHARED_CONFIG.KALSHI,
    DEMO_KEY_ID: import.meta.env.VITE_KALSHI_DEMO_KEY_ID || '',
    PROD_KEY_ID: import.meta.env.VITE_KALSHI_PROD_KEY_ID || '',
    // Private keys strictly excluded from frontend build
  },

  // Signal Interceptor
  RAPID_API_KEY: import.meta.env.VITE_RAPID_API_KEY || '',
};
