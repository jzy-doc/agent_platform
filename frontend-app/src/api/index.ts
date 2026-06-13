import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export interface User {
  id: number;
  username: string;
  created_at: string;
  api_key?: string;
  ai_base_url?: string;
  model?: string;
}

export interface Kb {
  id: number;
  name: string;
  description?: string;
  doc_count: number;
  created_at: string;
}

export interface Doc {
  id: number;
  filename: string;
  chunk_count: number;
  created_at: string;
}

export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

export const authApi = {
  register: (username: string, password: string) =>
    api.post<{ access_token: string }>('/auth/register', { username, password }),
  login: (username: string, password: string) =>
    api.post<{ access_token: string }>('/auth/login', { username, password }),
};

export const userApi = {
  me: () => api.get<User>('/users/me'),
  updateSettings: (data: { api_key?: string; ai_base_url?: string; model?: string }) =>
    api.put('/users/me/settings', data),
};

export const kbApi = {
  list: () => api.get<Kb[]>('/kb'),
  create: (name: string, description?: string) =>
    api.post<Kb>('/kb', { name, description }),
  delete: (kbId: number) => api.delete(`/kb/${kbId}`),
  listDocs: (kbId: number) => api.get<Doc[]>(`/kb/${kbId}/docs`),
  upload: (kbId: number, file: File, onProgress?: (pct: number) => void) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/kb/${kbId}/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => onProgress?.(Math.round((e.loaded * 100) / (e.total || 1))),
    });
  },
  deleteDoc: (kbId: number, docId: number) =>
    api.delete(`/kb/${kbId}/doc/${docId}`),
};

export const chatApi = {
  history: (kbId: number) => api.get<ChatMessage[]>(`/chat/history/${kbId}`),
  clearHistory: (kbId: number) => api.delete(`/chat/history/${kbId}`),
  stream: (kbId: number, message: string, topK = 5) => {
    const token = localStorage.getItem('token');
    return new EventSource(`/api/chat/stream?kb_id=${kbId}&message=${encodeURIComponent(message)}&top_k=${topK}&token=${token}`);
  },
};

export default api;
