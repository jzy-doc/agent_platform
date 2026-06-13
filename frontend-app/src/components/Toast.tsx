import { useState, useRef } from 'react';
import { CheckCircle, XCircle, Info, X } from 'lucide-react';

export type ToastType = 'success' | 'error' | 'info';

interface Toast {
  id: number;
  type: ToastType;
  message: string;
}

export function useToast() {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const counter = useRef(0);

  const addToast = (type: ToastType, message: string) => {
    const id = ++counter.current;
    setToasts((t) => [...t, { id, type, message }]);
    setTimeout(() => {
      setToasts((t) => t.filter((toast) => toast.id !== id));
    }, 3500);
  };

  const remove = (id: number) => setToasts((t) => t.filter((toast) => toast.id !== id));

  return { toasts, addToast, remove };
}

const icons = {
  success: <CheckCircle size={16} style={{ color: 'var(--color-success)' }} />,
  error: <XCircle size={16} style={{ color: 'var(--color-danger)' }} />,
  info: <Info size={16} style={{ color: 'var(--color-cyan)' }} />,
};

const colors = {
  success: 'rgba(16,185,129,0.1)',
  error: 'rgba(239,68,68,0.1)',
  info: 'rgba(34,211,238,0.1)',
};

export default function ToastContainer({ toasts, onRemove }: { toasts: Toast[]; onRemove: (id: number) => void }) {
  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 pointer-events-none">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="flex items-center gap-3 px-4 py-3 rounded-xl text-sm pointer-events-auto animate-fade-in"
          style={{
            background: colors[toast.type],
            border: `1px solid ${colors[toast.type].replace('0.1', '0.3')}`,
            backdropFilter: 'blur(12px)',
            minWidth: 280,
            maxWidth: 380,
          }}
        >
          {icons[toast.type]}
          <span className="flex-1" style={{ color: 'var(--color-text-primary)' }}>{toast.message}</span>
          <button onClick={() => onRemove(toast.id)} style={{ color: 'var(--color-text-muted)' }}>
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
