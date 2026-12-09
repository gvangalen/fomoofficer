import { apiClient } from './apiClient';

export type MobileUser = {
  id: number;
  email: string;
  role: string;
  is_active: boolean;
  deletion_requested_at?: string | null;
  first_name?: string | null;
  last_name?: string | null;
  ai_plan?: string | null;
  ai_requests_limit_day?: number | null;
  ai_requests_used_day?: number | null;
};

export type LoginResponse = {
  success: boolean;
  user: MobileUser;
  access_token?: string;
  refresh_token?: string;
  auth_mode?: string | null;
  token_transport?: string | null;
};

export type RefreshResponse = {
  success: boolean;
  access_token: string;
};

export const authApi = {
  health() {
    return apiClient.request<{ message: string; status: string }>('/api/health', {
      skipAuth: true,
      skipRefresh: true,
      timeoutMs: 4000,
    });
  },

  login(email: string, password: string) {
    return apiClient.request<LoginResponse>('/api/auth/login', {
      body: { email, password },
      method: 'POST',
      skipAuth: true,
      skipRefresh: true,
      timeoutMs: 30000,
    });
  },

  register(firstName: string, email: string, locale: string) {
    return apiClient.request<{ success: boolean; message: string }>('/api/auth/register', {
      body: { first_name: firstName, email, locale },
      method: 'POST',
      skipAuth: true,
      skipRefresh: true,
    });
  },

  requestPasswordReset(email: string, locale: string) {
    return apiClient.request<{ success: boolean; message: string }>('/api/auth/forgot-password', {
      body: { email, locale },
      method: 'POST',
      skipAuth: true,
      skipRefresh: true,
    });
  },

  resendVerification(email: string, locale: string) {
    return apiClient.request<{ success: boolean; message: string }>('/api/auth/verify-email/resend', {
      body: { email, locale },
      method: 'POST',
      skipAuth: true,
      skipRefresh: true,
    });
  },

  me() {
    return apiClient.get<MobileUser>('/api/auth/me');
  },

  logout() {
    return apiClient.request<{ success: boolean }>('/api/auth/logout', {
      method: 'POST',
      skipRefresh: true,
    });
  },

  requestAccountDeletion(password: string) {
    return apiClient.request<{ success: boolean; status: string; requested_at: string }>(
      '/api/auth/account-deletion/request',
      { body: { password, confirmation: 'DELETE' }, method: 'POST' },
    );
  },
};
