import { apiRequest } from './client';

export function parseTransactionText(text) {
  return apiRequest('/api/ai/parse-transaction', {
    method: 'POST',
    body: { text },
  });
}
