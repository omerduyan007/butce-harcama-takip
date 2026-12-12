import { apiRequest } from './client';

export function listBudgets(month) {
  const query = month ? `?month=${encodeURIComponent(month)}` : '';
  return apiRequest(`/api/budgets${query}`);
}

export function getBudgetStatus(month) {
  return apiRequest(`/api/budgets/status?month=${encodeURIComponent(month)}`);
}

export function upsertBudget(payload) {
  return apiRequest('/api/budgets', {
    method: 'POST',
    body: payload,
  });
}

export function updateBudget(budgetId, payload) {
  return apiRequest(`/api/budgets/${budgetId}`, {
    method: 'PUT',
    body: payload,
  });
}

export function deleteBudget(budgetId) {
  return apiRequest(`/api/budgets/${budgetId}`, {
    method: 'DELETE',
  });
}
