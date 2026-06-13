import { useState, useEffect, useCallback } from 'react';
import { userApi } from '../api';
import { useAuthStore } from '../store';
import { useToast } from '../components/Toast';
import Sidebar from '../components/Sidebar';
import ToastContainer from '../components/Toast';
import { Settings, Key, Globe, Cpu, Eye, EyeOff, Check, Loader2 } from 'lucide-react';

const MODELS = [
  'gpt-4o-mini', 'gpt-4o', 'gpt-4-turbo',
  'claude-3-5-sonnet-20240620', 'claude-3-opus-20240229',
  'deepseek-chat', 'qwen-plus',
];

export default function SettingsPage() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [baseUrl, setBaseUrl] = useState('');
  const [model, setModel] = useState('');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const user = useAuthStore((s) => s.user);
  const login = useAuthStore((s) => s.login);
  const token = useAuthStore((s) => s.token);
  const { toasts, addToast, remove } = useToast();

  const fetchUser = useCallback(async () => {
    try {
      const res = await userApi.me();
      setApiKey('');
      setBaseUrl(res.data.ai_base_url || '');
      setModel(res.data.model || 'gpt-4o-mini');
      login(token || '', res.data);
    } catch { /* ignore */ }
  }, [login, token]);

  useEffect(() => { fetchUser(); }, [fetchUser]);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    try {
      await userApi.updateSettings({
        api_key: apiKey || undefined,
        ai_base_url: baseUrl || undefined,
        model: model || undefined,
      });
      addToast('success', '设置已保存');
      setSaved(true);
      setApiKey('');
      setTimeout(() => setSaved(false), 2000);
    } catch {
      addToast('error', '保存失败，请重试');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen flex" style={{ background: 'var(--color-bg-primary)' }}>
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed(!sidebarCollapsed)} />

      <main className="flex-1 flex flex-col min-h-screen transition-all duration-300"
        style={{ marginLeft: sidebarCollapsed ? 64 : 240 }}>
        <header className="h-16 flex items-center px-8 flex-shrink-0"
          style={{ borderBottom: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}>
          <div>
            <h1 className="text-base font-semibold" style={{ color: 'var(--color-text-primary)' }}>设置</h1>
            <p className="text-xs mt-0.5" style={{ color: 'var(--color-text-muted)' }}>
              配置 AI API 和模型参数
            </p>
          </div>
        </header>

        <div className="flex-1 overflow-auto p-8 max-w-2xl">
          <div className="space-y-6">

            <section className="rounded-2xl p-6 animate-fade-in"
              style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}>
              <h2 className="text-sm font-semibold mb-4 flex items-center gap-2"
                style={{ color: 'var(--color-text-primary)' }}>
                <Key size={16} style={{ color: 'var(--color-accent)' }} />
                API 配置
              </h2>

              <div className="space-y-5">
                <div>
                  <label className="block text-xs font-medium mb-2" style={{ color: 'var(--color-text-secondary)' }}>
                    AI API Key
                  </label>
                  <div className="flex gap-2">
                    <div className="flex-1 relative">
                      <input
                        type={showKey ? 'text' : 'password'}
                        value={apiKey}
                        onChange={(e) => setApiKey(e.target.value)}
                        placeholder="sk-...（留空则保留当前配置）"
                        className="w-full px-4 py-2.5 pr-10 rounded-lg text-sm"
                        style={{
                          background: 'var(--color-bg-tertiary)',
                          border: '1px solid var(--color-border)',
                          color: 'var(--color-text-primary)',
                          fontFamily: 'var(--font-mono)',
                        }}
                      />
                      <button
                        onClick={() => setShowKey(!showKey)}
                        className="absolute right-3 top-1/2 -translate-y-1/2"
                        style={{ color: 'var(--color-text-muted)', background: 'none', border: 'none', cursor: 'pointer' }}
                      >
                        {showKey ? <EyeOff size={15} /> : <Eye size={15} />}
                      </button>
                    </div>
                  </div>
                  <p className="text-xs mt-1.5" style={{ color: 'var(--color-text-muted)' }}>
                    支持 OpenAI、Claude、DeepSeek 等兼容接口
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-medium mb-2" style={{ color: 'var(--color-text-secondary)' }}>
                    <Globe size={13} className="inline mr-1" />
                    API Base URL
                  </label>
                  <input
                    type="text"
                    value={baseUrl}
                    onChange={(e) => setBaseUrl(e.target.value)}
                    placeholder="https://api.openai.com/v1"
                    className="w-full px-4 py-2.5 rounded-lg text-sm"
                    style={{
                      background: 'var(--color-bg-tertiary)',
                      border: '1px solid var(--color-border)',
                      color: 'var(--color-text-primary)',
                      fontFamily: 'var(--font-mono)',
                    }}
                  />
                  <p className="text-xs mt-1.5" style={{ color: 'var(--color-text-muted)' }}>
                    OpenAI: https://api.openai.com/v1 · DeepSeek: https://api.deepseek.com ·
                    Claude: https://api.anthropic.com · DashScope: https://dashscope.aliyuncs.com/compatible-mode/v1
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-medium mb-2" style={{ color: 'var(--color-text-secondary)' }}>
                    <Cpu size={13} className="inline mr-1" />
                    模型
                  </label>
                  <select
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-lg text-sm"
                    style={{
                      background: 'var(--color-bg-tertiary)',
                      border: '1px solid var(--color-border)',
                      color: 'var(--color-text-primary)',
                    }}
                  >
                    {MODELS.map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                  <p className="text-xs mt-1.5" style={{ color: 'var(--color-text-muted)' }}>
                    选择用于问答的 AI 模型（需与 API Key 配套）
                  </p>
                </div>
              </div>

              <div className="mt-6 flex items-center gap-3">
                <button
                  onClick={handleSave}
                  disabled={saving}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium transition-all"
                  style={{
                    background: saved ? 'var(--color-success)' : 'var(--color-accent)',
                    color: '#fff',
                    border: 'none',
                    cursor: saving ? 'not-allowed' : 'pointer',
                    opacity: saving ? 0.7 : 1,
                  }}
                >
                  {saving ? <Loader2 size={15} className="animate-spin" /> : saved ? <Check size={15} /> : null}
                  {saved ? '已保存' : '保存设置'}
                </button>
              </div>
            </section>

            <section className="rounded-2xl p-6 animate-fade-in animate-fade-in-delay-1"
              style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}>
              <h2 className="text-sm font-semibold mb-4 flex items-center gap-2"
                style={{ color: 'var(--color-text-primary)' }}>
                <Settings size={16} style={{ color: 'var(--color-accent)' }} />
                账户信息
              </h2>
              <div className="space-y-3">
                <div className="flex items-center justify-between py-2.5 px-4 rounded-lg"
                  style={{ background: 'var(--color-bg-tertiary)' }}>
                  <span className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>用户名</span>
                  <span className="text-sm font-medium" style={{ color: 'var(--color-text-primary)' }}>
                    {user?.username}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2.5 px-4 rounded-lg"
                  style={{ background: 'var(--color-bg-tertiary)' }}>
                  <span className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>注册时间</span>
                  <span className="text-sm font-medium" style={{ color: 'var(--color-text-primary)' }}>
                    {user?.created_at ? new Date(user.created_at).toLocaleDateString('zh-CN') : '-'}
                  </span>
                </div>
              </div>
            </section>
          </div>
        </div>
      </main>

      <ToastContainer toasts={toasts} onRemove={remove} />
    </div>
  );
}
