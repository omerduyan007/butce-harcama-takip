import { apiRequest } from './client';

export function listCategories() {
  return apiRequest('/api/categories');
}
