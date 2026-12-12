import { apiRequest } from './client';

export function loginRequest(credentials) {
  return apiRequest('/api/auth/login', {
    method: 'POST',
    body: credentials,
    skipAuth: true,
  });
}

export function registerRequest(payload) {
  return apiRequest('/api/auth/register', {
    method: 'POST',
    body: payload,
    skipAuth: true,
  });
}

export function fetchCurrentUser() {
  return apiRequest('/api/auth/me');
}

export function updatePreferences(payload) {
  return apiRequest('/api/auth/me', {
    method: 'PATCH',
    body: payload,
  });
}
