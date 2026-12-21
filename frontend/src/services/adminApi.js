import { API_BASE_URL } from './api';

async function adminFetch(path, password, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/admin${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        'X-Admin-Password': password,
        ...(options.headers || {}),
      },
    });
  } catch (error) {
    if (error.name === 'TypeError') {
      throw new Error(`Unable to connect to backend server at ${API_BASE_URL}`);
    }
    throw error;
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    if (data && typeof data.detail === 'string') {
      detail = data.detail;
    } else if (data && Array.isArray(data.detail)) {
      detail = data.detail.map((d) => d.msg).join('; ');
    }
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }

  return data;
}

export const verifyAdmin = (password) =>
  adminFetch('/verify', password, { method: 'POST' });

export const getAdminStatus = (password) =>
  adminFetch('/status', password);

export const listDocuments = (password) =>
  adminFetch('/documents', password);

export const getDocument = (password, filename) =>
  adminFetch(`/documents/${encodeURIComponent(filename)}`, password);

export const saveDocument = (password, filename, content) =>
  adminFetch(`/documents/${encodeURIComponent(filename)}`, password, {
    method: 'PUT',
    body: JSON.stringify({ content }),
  });

export const deleteDocument = (password, filename) =>
  adminFetch(`/documents/${encodeURIComponent(filename)}`, password, {
    method: 'DELETE',
  });

export const listFaqs = (password) =>
  adminFetch('/faqs', password);

export const addFaq = (password, { question, answer, category }) =>
  adminFetch('/faqs', password, {
    method: 'POST',
    body: JSON.stringify({ question, answer, category }),
  });

export const updateFaq = (password, faqId, { question, answer, category }) =>
  adminFetch(`/faqs/${encodeURIComponent(faqId)}`, password, {
    method: 'PUT',
    body: JSON.stringify({ question, answer, category }),
  });

export const deleteFaq = (password, faqId) =>
  adminFetch(`/faqs/${encodeURIComponent(faqId)}`, password, {
    method: 'DELETE',
  });

export const reindexKnowledgeBase = (password) =>
  adminFetch('/reindex', password, { method: 'POST' });
