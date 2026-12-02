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

export const legalQuery = async (
  query,
  languageCode = null,
  sourceUrl = null,
  answerMode = 'student',
) => {
  const response = await api.post('/legal-query', {
    query,
    language_code: languageCode,
    source_url: sourceUrl,
    answer_mode: answerMode,
  });
  return response.data;
};

export const getCaseBrief = async (caseName, languageCode = null, answerMode = 'student') => {
  const response = await api.post('/case-brief', {
    case_name: caseName,
    language_code: languageCode,
    answer_mode: answerMode,
  });
  return response.data;
};

export const getCaseTimeline = async (caseName, sourceUrl = null) => {
  const response = await api.post('/case-timeline', {
    case_name: caseName,
    source_url: sourceUrl,
  });
  return response.data;
};

export const compareCases = async (
  case1,
  case2,
  case1SourceUrl = null,
  case2SourceUrl = null,
  case1LanguageCode = null,
  case2LanguageCode = null,
  answerMode = 'student',
) => {
  const response = await api.post('/compare-cases', {
    case1,
    case2,
    case1_source_url: case1SourceUrl,
    case2_source_url: case2SourceUrl,
    case1_language_code: case1LanguageCode,
    case2_language_code: case2LanguageCode,
    answer_mode: answerMode,
  });
  return response.data;
};

export const sendChatMessage = async (message, history = [], languageCode = null, answerMode = 'student') => {
  const response = await api.post('/chat', {
    message,
    conversation_history: history,
    language_code: languageCode,
    answer_mode: answerMode,
  });
  return response.data;
};

export const exportToDOCX = async (caseName, languageCode = null, answerMode = 'student') => {
  const response = await api.post('/export/docx',
    { case_name: caseName, language_code: languageCode, answer_mode: answerMode },
    { responseType: 'blob' }
  );
  return response.data;
};

export const transcribeAudio = async (audioBlob) => {
  const form = new FormData();
  const extension = audioBlob.type.includes('ogg') ? 'ogg' : audioBlob.type.includes('mp4') ? 'm4a' : 'webm';
  form.append('audio', audioBlob, `autocase-voice-query.${extension}`);
  // Override the shared JSON header. The browser supplies the multipart
  // boundary required by FastAPI's UploadFile parser.
  const response = await api.post('/transcribe', form, {
    headers: { 'Content-Type': undefined },
  });
  return response.data;
};

export const uploadLegalDocument = async (file) => {
  const form = new FormData();
  form.append('document', file, file.name);
  const response = await api.post('/documents/upload', form, {
    headers: { 'Content-Type': undefined },
  });
  return response.data;
};

export const listLegalDocuments = async () => {
  const response = await api.get('/documents');
  return response.data;
};

export const deleteLegalDocument = async (documentId) => {
  await api.delete(`/documents/${documentId}`);
};

export const analyzeLegalDocument = async (documentId) => {
  const response = await api.post(`/documents/${documentId}/analyze`);
  return response.data;
};

export const askLegalDocument = async (documentId, question) => {
  const response = await api.post(`/documents/${documentId}/ask`, { question });
  return response.data;
};

export const listResearchFolders = async () => {
  const response = await api.get('/workspace/folders');
  return response.data;
};

export const createResearchFolder = async (name) => {
  const response = await api.post('/workspace/folders', { name });
  return response.data;
};

export const renameResearchFolder = async (folderId, name) => {
  const response = await api.patch(`/workspace/folders/${folderId}`, { name });
  return response.data;
};

export const deleteResearchFolder = async (folderId) => {
  await api.delete(`/workspace/folders/${folderId}`);
};

export const listResearchItems = async (filters = {}) => {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== '') params.set(key, String(value));
  });
  const response = await api.get(`/workspace/items${params.toString() ? `?${params}` : ''}`);
  return response.data;
};

export const createResearchItem = async (item) => {
  const response = await api.post('/workspace/items', item);
  return response.data;
};

export const updateResearchItem = async (itemId, changes) => {
  const response = await api.patch(`/workspace/items/${itemId}`, changes);
  return response.data;
};

export const deleteResearchItem = async (itemId) => {
  await api.delete(`/workspace/items/${itemId}`);
};

export const exportResearchFolder = async (folderId, format = 'docx') => {
  const response = await api.get(`/workspace/folders/${folderId}/export`, {
    params: { format },
    responseType: 'blob',
  });
  return response.data;
};

export default api;
