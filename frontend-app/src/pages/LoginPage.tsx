import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authApi } from '../api';
import { useAuthStore } from '../store';
import { Shield } from 'lucide-react';

export default function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const login = useAuthStore((s) => s.login);
  const isAuth = useAuthStore((s) => s.isAuthenticated);
  const navigate = useNavigate();

  // DEBUG: log auth state
  useEffect(() => {
    console.log('[LoginPage] isAuthenticated:', isAuth);
    if (isAuth) {
      console.log('[LoginPage] already authenticated, redirecting to /');
      navigate('/', { replace: true });
    }
  }, [isAuth, navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      console.log('[LoginPage] calling authApi.login...');
      const res = await authApi.login(username, password);
      console.log('[LoginPage] authApi.login returned:', res.status, res.data.access_token?.slice(0, 20) + '...');
      console.log('[LoginPage] calling store login()...');
      login(res.data.access_token, { id: 0, username, created_at: '' });
      console.log('[LoginPage] store login() done, calling navigate("/")...');
      navigate('/');
      console.log('[LoginPage] navigate("/") called');
    } catch (err: any) {
      console.error('[LoginPage] login error:', err?.response?.status, err?.response?.data);
      setError(err?.response?.data?.detail || '用户名或密码错误');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: 'var(--color-bg-primary)' }}>
      <div className="w-full max-w-md px-6">
        <div className="text-center mb-8 animate-fade-in">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4"
            style={{ background: 'var(--color-accent-muted)', border: '1px solid var(--color-accent)' }}>
            <Shield size={28} style={{ color: 'var(--color-accent)' }} />
          </div>
          <h1 className="text-2xl font-semibold" style={{ color: 'var(--color-text-primary)' }}>
            Agent Platform
          </h1>
          <p className="mt-2 text-sm" style={{ color: 'var(--color-text-secondary)' }}>
            基于知识库的智能问答框架
          </p>
        </div>

        <form onSubmit={handleSubmit}
          className="animate-fade-in animate-fade-in-delay-1 rounded-2xl p-8"
          style={{
            background: 'var(--color-bg-secondary)',
            border: '1px solid var(--color-border)',
            boxShadow: '0 0 0 1px rgba(255,255,255,0.03), 0 8px 32px rgba(0,0,0,0.5)'
          }}>
          <h2 className="text-lg font-semibold mb-6" style={{ color: 'var(--color-text-primary)' }}>
            登录账户
          </h2>

          {error && (
            <div className="mb-4 px-4 py-3 rounded-lg text-sm"
              style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', color: 'var(--color-danger)' }}>
              {error}
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1.5" style={{ color: 'var(--color-text-secondary)' }}>
                用户名
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="输入用户名"
                required
                minLength={3}
                className="w-full px-4 py-3 rounded-lg text-sm transition-all"
                style={{
                  background: 'var(--color-bg-tertiary)',
                  border: '1px solid var(--color-border)',
                  color: 'var(--color-text-primary)',
                }}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5" style={{ color: 'var(--color-text-secondary)' }}>
                密码
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="输入密码"
                required
                minLength={6}
                className="w-full px-4 py-3 rounded-lg text-sm transition-all"
                style={{
                  background: 'var(--color-bg-tertiary)',
                  border: '1px solid var(--color-border)',
                  color: 'var(--color-text-primary)',
                }}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-6 py-3 rounded-lg font-medium text-sm transition-all"
            style={{
              background: loading ? 'var(--color-accent-muted)' : 'var(--color-accent)',
              color: loading ? 'var(--color-text-secondary)' : '#fff',
              cursor: loading ? 'not-allowed' : 'pointer',
              border: 'none',
            }}
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                登录中...
              </span>
            ) : '登录'}
          </button>

          <p className="text-center mt-4 text-sm" style={{ color: 'var(--color-text-muted)' }}>
            还没有账户？{' '}
            <Link to="/register" className="font-medium transition-colors hover:opacity-80"
              style={{ color: 'var(--color-accent)' }}>
              注册账号
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
