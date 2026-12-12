import { apiRequest } from './client';

export function listTransactions(filters = {}) {
  const params = new URLSearchParams();
  if (filters.start_date) params.set('start_date', filters.start_date);
  if (filters.end_date) params.set('end_date', filters.end_date);
  if (filters.category_id) params.set('category_id', String(filters.category_id));
  if (filters.type) params.set('type', filters.type);

  const query = params.toString();
  return apiRequest(query ? `/api/transactions?${query}` : '/api/transactions');
}

export function createTransaction(payload) {
  return apiRequest('/api/transactions', {
    method: 'POST',
    body: payload,
  });
}

export function updateTransaction(transactionId, payload) {
  return apiRequest(`/api/transactions/${transactionId}`, {
    method: 'PUT',
    body: payload,
  });
}

export function deleteTransaction(transactionId) {
  return apiRequest(`/api/transactions/${transactionId}`, {
    method: 'DELETE',
  });
}
