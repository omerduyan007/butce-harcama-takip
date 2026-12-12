import { apiRequest } from './client';

export function getMonthlySummary(month) {
  return apiRequest(`/api/reports/summary?month=${encodeURIComponent(month)}`);
}

export function getCategoryBreakdown(month) {
  return apiRequest(`/api/reports/category-breakdown?month=${encodeURIComponent(month)}`);
}

export function getForecast() {
  return apiRequest('/api/reports/forecast');
}

export function getAnomalies(month) {
  return apiRequest(`/api/reports/anomalies?month=${encodeURIComponent(month)}`);
}
