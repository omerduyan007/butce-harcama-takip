import { apiRequest } from './client';

export function listCategories() {
  return apiRequest('/api/categories');
}

export function createCategory(payload) {
  return apiRequest('/api/categories', {
    method: 'POST',
    body: payload,
  });
}

export function deleteCategory(categoryId) {
  return apiRequest(`/api/categories/${categoryId}`, {
    method: 'DELETE',
  });
}
