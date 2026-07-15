import axios from 'axios';
import { supabase } from './supabase';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

// Attach Supabase JWT to every request
api.interceptors.request.use(async (config) => {
  const { data: { session } } = await supabase.auth.getSession();
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  return config;
});

// ── Existing endpoints (unchanged) ───────────────────────────────────────────

export const legalQuery = async (query) => {
  const response = await api.post('/legal-query', { query });
  return response.data;
};

export const getCaseBrief = async (caseName) => {
  const response = await api.post('/case-brief', { case_name: caseName });
  return response.data;
};

export const compareCases = async (case1, case2) => {
  const response = await api.post('/compare-cases', { case1, case2 });
  return response.data;
};

export const sendChatMessage = async (message, history = [], sessionId = null, docId = null) => {
  const response = await api.post('/chat', {
    message,
    conversation_history: history,
    session_id: sessionId,
    doc_id: docId,
  });
  return response.data;
};

export const exportToDOCX = async (caseName) => {
  const response = await api.post('/export/docx',
    { case_name: caseName },
    { responseType: 'blob' }
  );
  return response.data;
};

// ── Feature 1: PDF Upload & Analysis ─────────────────────────────────────────

export const uploadPDF = async (file, onUploadProgress) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/pdf/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress,
  });
  return response.data;
};

export const deletePDF = async (docId) => {
  const response = await api.delete(`/pdf/${docId}`);
  return response.data;
};

export const listPDFs = async () => {
  const response = await api.get('/pdf/list');
  return response.data;
};

// ── Feature 2: Chat History ───────────────────────────────────────────────────

export const createSession = async (userId, title = 'New Chat') => {
  const response = await api.post('/history/sessions', { user_id: userId, title });
  return response.data;
};

export const listSessions = async (userId) => {
  const response = await api.get(`/history/sessions/${userId}`);
  return response.data;
};

export const getMessages = async (sessionId) => {
  const response = await api.get(`/history/sessions/${sessionId}/messages`);
  return response.data;
};

export const renameSession = async (sessionId, userId, title) => {
  const response = await api.patch(`/history/sessions/${sessionId}?user_id=${userId}`, { title });
  return response.data;
};

export const deleteSession = async (sessionId, userId) => {
  const response = await api.delete(`/history/sessions/${sessionId}?user_id=${userId}`);
  return response.data;
};

export default api;
