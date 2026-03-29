import axios from 'axios';
import { supabase } from './supabase';

const API_BASE_URL = 'http://localhost:8000/api/v1';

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

export const sendChatMessage = async (message, history = []) => {
  const response = await api.post('/chat', {
    message,
    conversation_history: history,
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

export default api;
