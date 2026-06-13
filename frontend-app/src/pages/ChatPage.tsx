import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import { chatApi, kbApi } from '../api';
import { useKbStore } from '../store';
import { useToast } from '../components/Toast';
import Sidebar from '../components/Sidebar';
import ToastContainer from '../components/Toast';
import {
  Send, Trash2, MessageSquare, Loader2,
  BookOpen, AlertCircle, ChevronDown
} from 'lucide-react';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  loading?: boolean;
}

export default function ChatPage() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [showKbDropdown, setShowKbDropdown] = useState(false);
  const { kbs, selectedKbId, setSelectedKbId, setKbs } = useKbStore();
  const { toasts, addToast, remove } = useToast();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const navigate = useNavigate();

  const selectedKb = kbs.find((k) => k.id === selectedKbId);

  const fetchKbs = useCallback(async () => {
    try {
      const res = await kbApi.list();
      setKbs(res.data);
      if (res.data.length > 0 && !selectedKbId) {
        setSelectedKbId(res.data[0].id);
      }
    } catch { /* silently fail */ }
  }, [setKbs, selectedKbId, setSelectedKbId]);

  useEffect(() => {
    fetchKbs();
  }, [fetchKbs]);

  useEffect(() => {
    if (selectedKbId) {
      setMessages([]);
      chatApi.history(selectedKbId).then((res) => {
        const msgs = res.data.map((m) => ({
          id: `hist-${m.id}`,
          role: m.role as 'user' | 'assistant',
          content: m.content,
        }));
        setMessages(msgs);
      }).catch(() => {});
    }
  }, [selectedKbId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || sending || !selectedKbId) return;

    const userMsgId = `user-${Date.now()}`;
    const assistantMsgId = `asst-${Date.now()}`;
    const text = input.trim();
    setInput('');
    setSending(true);

    setMessages((prev) => [
      ...prev,
      { id: userMsgId, role: 'user', content: text },
      { id: assistantMsgId, role: 'assistant', content: '', loading: true },
    ]);

    const token = localStorage.getItem('token');
    const url = `/api/chat/stream?kb_id=${selectedKbId}&message=${encodeURIComponent(text)}&top_k=5`;

    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(err.detail || 'Request failed');
      }

      const reader = resp.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      setMessages((prev) =>
        prev.map((m) => (m.id === assistantMsgId ? { ...m, loading: false } : m))
      );

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') break;
            try {
              const parsed = JSON.parse(data);
              if (parsed.token) {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantMsgId
                      ? { ...m, content: m.content + parsed.token }
                      : m
                  )
                );
              }
            } catch { /* ignore parse errors */ }
          }
        }
      }
    } catch (err: any) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? { ...m, content: `错误: ${err.message || '请求失败，请检查 API Key 和知识库配置'}`, loading: false }
            : m
        )
      );
      addToast('error', err.message || '发送消息失败');
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (!selectedKbId) return;
    try {
      await chatApi.clearHistory(selectedKbId);
      setMessages([]);
      addToast('success', '对话已清空');
    } catch {
      addToast('error', '清空失败');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="min-h-screen flex" style={{ background: 'var(--color-bg-primary)' }}>
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed(!sidebarCollapsed)} />

      <main className="flex-1 flex flex-col min-h-screen transition-all duration-300"
        style={{ marginLeft: sidebarCollapsed ? 64 : 240 }}>
        <header className="h-16 flex items-center justify-between px-8 flex-shrink-0"
          style={{ borderBottom: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}>
          <div className="flex items-center gap-4">
            <h1 className="text-base font-semibold" style={{ color: 'var(--color-text-primary)' }}>智能问答</h1>

            <div className="relative">
              <button
                onClick={() => setShowKbDropdown(!showKbDropdown)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                style={{
                  background: 'var(--color-bg-tertiary)',
                  border: '1px solid var(--color-border)',
                  color: 'var(--color-text-secondary)',
                  cursor: 'pointer',
                }}
              >
                <BookOpen size={13} style={{ color: 'var(--color-accent)' }} />
                {selectedKb ? selectedKb.name : '选择知识库'}
                <ChevronDown size={13} />
              </button>

              {showKbDropdown && (
                <div
                  className="absolute top-full left-0 mt-1.5 rounded-xl py-1.5 z-20 animate-fade-in min-w-52"
                  style={{
                    background: 'var(--color-bg-secondary)',
                    border: '1px solid var(--color-border)',
                    boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
                  }}
                >
                  {kbs.length === 0 ? (
                    <div className="px-4 py-3 text-xs" style={{ color: 'var(--color-text-muted)' }}>
                      还没有知识库，去创建一个
                    </div>
                  ) : (
                    kbs.map((kb) => (
                      <button
                        key={kb.id}
                        onClick={() => { setSelectedKbId(kb.id); setShowKbDropdown(false); }}
                        className="w-full text-left px-4 py-2.5 text-sm transition-all flex items-center gap-2"
                        style={{
                          background: selectedKbId === kb.id ? 'var(--color-accent-muted)' : 'transparent',
                          color: selectedKbId === kb.id ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                          border: 'none',
                          cursor: 'pointer',
                        }}
                      >
                        <BookOpen size={13} />
                        {kb.name}
                        <span className="ml-auto text-xs" style={{ color: 'var(--color-text-muted)' }}>
                          {kb.doc_count} 文档
                        </span>
                      </button>
                    ))
                  )}
                  <div className="mt-1 pt-1.5" style={{ borderTop: '1px solid var(--color-border)' }}>
                    <button
                      onClick={() => { setShowKbDropdown(false); navigate('/'); }}
                      className="w-full text-left px-4 py-2 text-xs flex items-center gap-2 transition-all"
                      style={{ background: 'transparent', color: 'var(--color-accent)', border: 'none', cursor: 'pointer' }}
                    >
                      + 新建知识库
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>

          {messages.length > 0 && (
            <button
              onClick={handleClear}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs transition-all"
              style={{ background: 'transparent', color: 'var(--color-text-muted)', border: '1px solid var(--color-border)', cursor: 'pointer' }}
            >
              <Trash2 size={13} />
              清空对话
            </button>
          )}
        </header>

        <div className="flex-1 flex flex-col overflow-hidden">
          {!selectedKbId ? (
            <div className="flex-1 flex flex-col items-center justify-center animate-fade-in">
              <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4"
                style={{ background: 'var(--color-accent-muted)', border: '1px solid rgba(99,102,241,0.2)' }}>
                <MessageSquare size={28} style={{ color: 'var(--color-accent)' }} />
              </div>
              <h3 className="text-lg font-medium mb-2" style={{ color: 'var(--color-text-primary)' }}>
                选择一个知识库开始问答
              </h3>
              <p className="text-sm mb-6" style={{ color: 'var(--color-text-muted)' }}>
                从上方下拉菜单选择一个知识库，或先创建新的知识库
              </p>
              <button
                onClick={() => navigate('/')}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium transition-all"
                style={{ background: 'var(--color-accent)', color: '#fff', border: 'none', cursor: 'pointer' }}
              >
                <BookOpen size={16} />
                管理知识库
              </button>
            </div>
          ) : messages.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center animate-fade-in">
              <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4"
                style={{ background: 'var(--color-accent-muted)', border: '1px solid rgba(99,102,241,0.2)' }}>
                <MessageSquare size={28} style={{ color: 'var(--color-accent)' }} />
              </div>
              <h3 className="text-lg font-medium mb-2" style={{ color: 'var(--color-text-primary)' }}>
                开始与 {selectedKb?.name} 对话
              </h3>
              <p className="text-sm mb-2" style={{ color: 'var(--color-text-muted)' }}>
                基于 {selectedKb?.doc_count || 0} 个文档进行智能问答
              </p>
              <div className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg"
                style={{ background: 'var(--color-cyan-muted)', color: 'var(--color-cyan)', border: '1px solid rgba(34,211,238,0.2)' }}>
                <BookOpen size={12} />
                {selectedKb?.name}
              </div>
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto px-8 py-6 space-y-6">
              {messages.map((msg, i) => (
                <div key={msg.id} className="animate-fade-in" style={{ animationDelay: `${Math.min(i, 5) * 30}ms` }}>
                  {msg.role === 'user' ? (
                    <div className="flex justify-end">
                      <div
                        className="max-w-2xl rounded-2xl px-5 py-3 text-sm"
                        style={{
                          background: 'var(--color-accent)',
                          color: '#fff',
                          borderBottomRightRadius: 4,
                        }}
                      >
                        {msg.content}
                      </div>
                    </div>
                  ) : (
                    <div className="flex justify-start">
                      <div className="max-w-2xl rounded-2xl px-5 py-3 text-sm"
                        style={{
                          background: 'var(--color-bg-secondary)',
                          border: '1px solid var(--color-border)',
                          borderBottomLeftRadius: 4,
                        }}>
                        {msg.loading ? (
                          <div className="flex items-center gap-2" style={{ color: 'var(--color-text-muted)' }}>
                            <Loader2 size={14} className="animate-spin" />
                            <span className="text-xs">正在思考...</span>
                          </div>
                        ) : (
                          <div className="prose prose-sm prose-invert max-w-none"
                            style={{ color: 'var(--color-text-primary)' }}>
                            <ReactMarkdown>{msg.content}</ReactMarkdown>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}

          <div className="flex-shrink-0 px-8 pb-6 pt-3"
            style={{ borderTop: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}>
            {!selectedKbId ? (
              <div className="flex items-center gap-2 px-4 py-3 rounded-xl text-sm"
                style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.2)', color: 'var(--color-danger)' }}>
                <AlertCircle size={15} />
                请先从上方选择一个知识库
              </div>
            ) : (
              <div className="flex items-end gap-3">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder={`向 ${selectedKb?.name} 提问...`}
                  rows={1}
                  className="flex-1 px-4 py-3 rounded-xl text-sm resize-none transition-all"
                  style={{
                    background: 'var(--color-bg-tertiary)',
                    border: '1px solid var(--color-border)',
                    color: 'var(--color-text-primary)',
                    maxHeight: 120,
                    overflowY: 'auto',
                    fontFamily: 'var(--font-sans)',
                  }}
                  onInput={(e) => {
                    const t = e.target as HTMLTextAreaElement;
                    t.style.height = 'auto';
                    t.style.height = Math.min(t.scrollHeight, 120) + 'px';
                  }}
                />
                <button
                  onClick={handleSend}
                  disabled={sending || !input.trim()}
                  className="flex-shrink-0 w-11 h-11 rounded-xl flex items-center justify-center transition-all"
                  style={{
                    background: sending || !input.trim() ? 'var(--color-bg-tertiary)' : 'var(--color-accent)',
                    color: sending || !input.trim() ? 'var(--color-text-muted)' : '#fff',
                    border: 'none',
                    cursor: sending || !input.trim() ? 'not-allowed' : 'pointer',
                  }}
                >
                  {sending ? (
                    <Loader2 size={18} className="animate-spin" />
                  ) : (
                    <Send size={18} />
                  )}
                </button>
              </div>
            )}
            <p className="text-xs mt-2 text-center" style={{ color: 'var(--color-text-muted)' }}>
              基于知识库检索增强生成，回答仅供参考
            </p>
          </div>
        </div>
      </main>

      <ToastContainer toasts={toasts} onRemove={remove} />
    </div>
  );
}
