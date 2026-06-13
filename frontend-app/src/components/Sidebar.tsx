import { NavLink, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store';
import { MessageSquare, Settings, LogOut, Menu, X, Layers } from 'lucide-react';

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

const navItems = [
  { to: '/', icon: Layers, label: '知识库', end: true },
  { to: '/chat', icon: MessageSquare, label: '智能问答' },
  { to: '/settings', icon: Settings, label: '设置' },
];

export default function Sidebar({ collapsed, onToggle }: SidebarProps) {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      {collapsed && (
        <button
          onClick={onToggle}
          className="fixed top-4 left-4 z-50 p-2 rounded-lg transition-all lg:hidden"
          style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
        >
          <Menu size={20} style={{ color: 'var(--color-text-secondary)' }} />
        </button>
      )}

      <aside
        className="fixed top-0 left-0 h-full z-40 flex flex-col transition-all duration-300"
        style={{
          width: collapsed ? '64px' : '240px',
          background: 'var(--color-bg-secondary)',
          borderRight: '1px solid var(--color-border)',
        }}
      >
        <div className="flex items-center justify-between h-16 px-4 flex-shrink-0"
          style={{ borderBottom: '1px solid var(--color-border)' }}>
          {!collapsed && (
            <div className="flex items-center gap-2.5">
              <div className="w-7 h-7 rounded-lg flex items-center justify-center"
                style={{ background: 'var(--color-accent-muted)', border: '1px solid rgba(99,102,241,0.3)' }}>
                <Layers size={15} style={{ color: 'var(--color-accent)' }} />
              </div>
              <span className="font-semibold text-sm" style={{ color: 'var(--color-text-primary)' }}>
                Agent Platform
              </span>
            </div>
          )}
          <button
            onClick={onToggle}
            className="ml-auto p-1.5 rounded-lg transition-all flex-shrink-0"
            style={{ color: 'var(--color-text-muted)' }}
          >
            {collapsed ? <Menu size={18} /> : <X size={18} />}
          </button>
        </div>

        <nav className="flex-1 py-3 px-2 space-y-1 overflow-y-auto">
          {navItems.map(({ to, icon: Icon, label, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.625rem 0.75rem',
                borderRadius: '0.5rem',
                fontSize: '0.875rem',
                fontWeight: 500,
                transition: 'all',
                background: isActive ? 'var(--color-accent-muted)' : 'transparent',
                color: isActive ? 'var(--color-accent)' : 'var(--color-text-secondary)',
                border: isActive ? '1px solid rgba(99,102,241,0.2)' : '1px solid transparent',
              })}
            >
              <Icon size={18} className="flex-shrink-0" />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-3 space-y-2 flex-shrink-0" style={{ borderTop: '1px solid var(--color-border)' }}>
          {!collapsed && user && (
            <div className="px-3 py-2 rounded-lg" style={{ background: 'var(--color-bg-tertiary)' }}>
              <p className="text-xs font-medium truncate" style={{ color: 'var(--color-text-primary)' }}>
                {user.username}
              </p>
              <p className="text-xs truncate" style={{ color: 'var(--color-text-muted)' }}>
                已登录
              </p>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all"
            style={{ color: 'var(--color-text-muted)' }}
          >
            <LogOut size={18} className="flex-shrink-0" />
            {!collapsed && <span>退出登录</span>}
          </button>
        </div>
      </aside>
    </>
  );
}
