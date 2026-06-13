import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { kbApi } from '../api';
import { useKbStore } from '../store';
import { useToast } from '../components/Toast';
import Modal from '../components/Modal';
import Sidebar from '../components/Sidebar';
import ToastContainer from '../components/Toast';
import {
  Plus, Trash2, Upload, FileText, BookOpen,
  Loader2, ChevronRight, Clock
} from 'lucide-react';

export default function KbPage() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteKb, setDeleteKb] = useState<{ id: number; name: string } | null>(null);
  const [selectedKb, setSelectedKb] = useState<number | null>(null);
  const [kbDocs, setKbDocs] = useState<Record<number, { id: number; filename: string; chunk_count: number; created_at: string }[]>>({});
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [createName, setCreateName] = useState('');
  const [createDesc, setCreateDesc] = useState('');
  const [creating, setCreating] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { kbs, setKbs, removeKb, addKb, selectedKbId, setSelectedKbId } = useKbStore();
  const { toasts, addToast, remove } = useToast();
  const navigate = useNavigate();

  const fetchKbs = useCallback(async () => {
    try {
      const res = await kbApi.list();
      setKbs(res.data);
    } catch { /* silently fail */ }
  }, [setKbs]);

  useEffect(() => {
    fetchKbs();
  }, [fetchKbs]);

  useEffect(() => {
    const loadDocs = async (kbId: number) => {
      try {
        const res = await kbApi.listDocs(kbId);
        setKbDocs((prev) => ({ ...prev, [kbId]: res.data }));
      } catch { /* ignore */ }
    };
    kbs.forEach((kb) => {
      if (!kbDocs[kb.id]) loadDocs(kb.id);
    });
  }, [kbs]);

  const handleCreate = async () => {
    if (!createName.trim()) return;
    setCreating(true);
    try {
      const res = await kbApi.create(createName.trim(), createDesc.trim() || undefined);
      addKb(res.data);
      setCreateOpen(false);
      setCreateName('');
      setCreateDesc('');
      addToast('success', '知识库创建成功');
    } catch {
      addToast('error', '创建失败，请重试');
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteKb) return;
    setDeleting(true);
    try {
      await kbApi.delete(deleteKb.id);
      removeKb(deleteKb.id);
      if (selectedKbId === deleteKb.id) setSelectedKbId(null);
      setDeleteOpen(false);
      addToast('success', '知识库已删除');
    } catch {
      addToast('error', '删除失败，请重试');
    } finally {
      setDeleting(false);
    }
  };

  const handleUpload = async (kbId: number, file: File) => {
    setUploading(true);
    setUploadProgress(0);
    try {
      await kbApi.upload(kbId, file, (pct) => setUploadProgress(pct));
      const res = await kbApi.listDocs(kbId);
      setKbDocs((prev) => ({ ...prev, [kbId]: res.data }));
      addToast('success', `${file.name} 上传并处理完成`);
    } catch (err: any) {
      addToast('error', err.response?.data?.detail || '上传失败');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDeleteDoc = async (kbId: number, docId: number) => {
    try {
      await kbApi.deleteDoc(kbId, docId);
      setKbDocs((prev) => ({
        ...prev,
        [kbId]: (prev[kbId] || []).filter((d) => d.id !== docId),
      }));
      addToast('success', '文档已删除');
    } catch {
      addToast('error', '删除失败');
    }
  };

  const handleStartChat = (kbId: number) => {
    setSelectedKbId(kbId);
    navigate('/chat');
  };

  const docs = selectedKb ? (kbDocs[selectedKb] || []) : [];

  return (
    <div className="min-h-screen flex" style={{ background: 'var(--color-bg-primary)' }}>
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed(!sidebarCollapsed)} />

      <main className={`flex-1 flex flex-col min-h-screen transition-all duration-300`}
        style={{ marginLeft: sidebarCollapsed ? 64 : 240 }}>
        <header className="h-16 flex items-center justify-between px-8 flex-shrink-0"
          style={{ borderBottom: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}>
          <div>
            <h1 className="text-base font-semibold" style={{ color: 'var(--color-text-primary)' }}>知识库管理</h1>
            <p className="text-xs mt-0.5" style={{ color: 'var(--color-text-muted)' }}>
              上传 Markdown 文档，构建你的专属知识库
            </p>
          </div>
          <button
            onClick={() => setCreateOpen(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all"
            style={{
              background: 'var(--color-accent)',
              color: '#fff',
              border: 'none',
              cursor: 'pointer',
            }}
          >
            <Plus size={16} />
            新建知识库
          </button>
        </header>

        <div className="flex-1 overflow-auto p-8">
          {kbs.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-24 animate-fade-in">
              <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4"
                style={{ background: 'var(--color-accent-muted)', border: '1px solid rgba(99,102,241,0.2)' }}>
                <BookOpen size={28} style={{ color: 'var(--color-accent)' }} />
              </div>
              <h3 className="text-lg font-medium mb-2" style={{ color: 'var(--color-text-primary)' }}>
                还没有知识库
              </h3>
              <p className="text-sm mb-6" style={{ color: 'var(--color-text-muted)' }}>
                创建一个知识库，开始上传你的 Markdown 文档
              </p>
              <button
                onClick={() => setCreateOpen(true)}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium transition-all"
                style={{ background: 'var(--color-accent)', color: '#fff', border: 'none', cursor: 'pointer' }}
              >
                <Plus size={16} />
                创建知识库
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-1 space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider mb-3"
                  style={{ color: 'var(--color-text-muted)' }}>
                  知识库列表
                </h3>
                {kbs.map((kb, i) => (
                  <button
                    key={kb.id}
                    onClick={() => setSelectedKb(kb.id)}
                    className="w-full text-left px-4 py-3.5 rounded-xl transition-all animate-fade-in text-sm"
                    style={{
                      animationDelay: `${i * 50}ms`,
                      background: selectedKb === kb.id ? 'var(--color-accent-muted)' : 'var(--color-bg-secondary)',
                      border: selectedKb === kb.id
                        ? '1px solid rgba(99,102,241,0.3)'
                        : '1px solid var(--color-border)',
                      color: 'var(--color-text-primary)',
                      cursor: 'pointer',
                    }}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <BookOpen size={15} style={{ color: 'var(--color-accent)' }} />
                        <span className="font-medium">{kb.name}</span>
                      </div>
                      <span className="text-xs px-2 py-0.5 rounded-md"
                        style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-muted)' }}>
                        {kb.doc_count} 文档
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 mt-1.5 ml-7">
                      <Clock size={11} style={{ color: 'var(--color-text-muted)' }} />
                      <span className="text-xs" style={{ color: 'var(--color-text-muted)' }}>
                        {new Date(kb.created_at).toLocaleDateString('zh-CN')}
                      </span>
                    </div>
                  </button>
                ))}
              </div>

              <div className="lg:col-span-2">
                {selectedKb ? (
                  <div className="animate-fade-in">
                    <div className="flex items-center justify-between mb-5">
                      <div>
                        <h2 className="text-base font-semibold" style={{ color: 'var(--color-text-primary)' }}>
                          {kbs.find((k) => k.id === selectedKb)?.name}
                        </h2>
                        <p className="text-xs mt-0.5" style={{ color: 'var(--color-text-muted)' }}>
                          {docs.length} 个文档 · {docs.reduce((s, d) => s + d.chunk_count, 0)} 个文本块
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleStartChat(selectedKb)}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                          style={{ background: 'var(--color-accent)', color: '#fff', border: 'none', cursor: 'pointer' }}
                        >
                          <Upload size={13} />
                          开始问答
                        </button>
                        <button
                          onClick={() => {
                            const kb = kbs.find((k) => k.id === selectedKb);
                            if (kb) { setDeleteKb({ id: kb.id, name: kb.name }); setDeleteOpen(true); }
                          }}
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
                          style={{ background: 'rgba(239,68,68,0.1)', color: 'var(--color-danger)', border: '1px solid rgba(239,68,68,0.2)', cursor: 'pointer' }}
                        >
                          <Trash2 size={13} />
                          删除
                        </button>
                      </div>
                    </div>

                    <div
                      className="border-2 border-dashed rounded-2xl p-8 text-center mb-6 transition-all cursor-pointer"
                      style={{ borderColor: uploading ? 'var(--color-accent)' : 'var(--color-border)' }}
                      onDragOver={(e) => { e.preventDefault(); }}
                      onDrop={(e) => {
                        e.preventDefault();
                        const file = e.dataTransfer.files[0];
                        if (file && file.name.endsWith('.md')) handleUpload(selectedKb, file);
                        else addToast('error', '只支持 .md 文件');
                      }}
                      onClick={() => fileInputRef.current?.click()}
                    >
                      <input
                        ref={fileInputRef}
                        type="file"
                        accept=".md"
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) handleUpload(selectedKb, file);
                        }}
                      />
                      {uploading ? (
                        <div>
                          <Loader2 size={28} className="animate-spin mx-auto mb-3"
                            style={{ color: 'var(--color-accent)' }} />
                          <p className="text-sm font-medium" style={{ color: 'var(--color-text-primary)' }}>
                            正在处理文档...
                          </p>
                          <div className="w-48 h-1 rounded-full mx-auto mt-3 overflow-hidden"
                            style={{ background: 'var(--color-bg-tertiary)' }}>
                            <div className="h-full rounded-full transition-all"
                              style={{ width: `${uploadProgress}%`, background: 'var(--color-accent)' }} />
                          </div>
                          <p className="text-xs mt-2" style={{ color: 'var(--color-text-muted)' }}>
                            {uploadProgress}%
                          </p>
                        </div>
                      ) : (
                        <div>
                          <Upload size={28} className="mx-auto mb-3" style={{ color: 'var(--color-text-muted)' }} />
                          <p className="text-sm font-medium mb-1" style={{ color: 'var(--color-text-primary)' }}>
                            点击或拖拽上传 Markdown 文件
                          </p>
                          <p className="text-xs" style={{ color: 'var(--color-text-muted)' }}>
                            支持 .md 格式，文件将自动分块并向量化
                          </p>
                        </div>
                      )}
                    </div>

                    {docs.length === 0 ? (
                      <div className="text-center py-12" style={{ background: 'var(--color-bg-secondary)', borderRadius: 12, border: '1px solid var(--color-border)' }}>
                        <FileText size={24} className="mx-auto mb-2" style={{ color: 'var(--color-text-muted)' }} />
                        <p className="text-sm" style={{ color: 'var(--color-text-muted)' }}>
                          还没有上传任何文档
                        </p>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {docs.map((doc) => (
                          <div key={doc.id}
                            className="flex items-center justify-between px-4 py-3 rounded-xl transition-all"
                            style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}>
                            <div className="flex items-center gap-3">
                              <FileText size={16} style={{ color: 'var(--color-cyan)' }} />
                              <div>
                                <p className="text-sm font-medium" style={{ color: 'var(--color-text-primary)' }}>
                                  {doc.filename}
                                </p>
                                <p className="text-xs" style={{ color: 'var(--color-text-muted)' }}>
                                  {doc.chunk_count} 个文本块 · {new Date(doc.created_at).toLocaleDateString('zh-CN')}
                                </p>
                              </div>
                            </div>
                            <button
                              onClick={() => handleDeleteDoc(selectedKb, doc.id)}
                              className="p-1.5 rounded-lg transition-all"
                              style={{ color: 'var(--color-text-muted)', cursor: 'pointer', background: 'transparent', border: 'none' }}
                            >
                              <Trash2 size={15} />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center h-full py-24">
                    <ChevronRight size={32} style={{ color: 'var(--color-text-muted)' }} />
                    <p className="mt-2 text-sm" style={{ color: 'var(--color-text-muted)' }}>
                      从左侧选择一个知识库
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </main>

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="创建知识库"
        footer={
          <>
            <button
              onClick={() => setCreateOpen(false)}
              className="px-4 py-2 rounded-lg text-sm"
              style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)', border: '1px solid var(--color-border)', cursor: 'pointer' }}
            >
              取消
            </button>
            <button
              onClick={handleCreate}
              disabled={creating || !createName.trim()}
              className="px-4 py-2 rounded-lg text-sm font-medium"
              style={{ background: 'var(--color-accent)', color: '#fff', border: 'none', cursor: creating ? 'not-allowed' : 'pointer', opacity: creating ? 0.6 : 1 }}
            >
              {creating ? '创建中...' : '创建'}
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1.5" style={{ color: 'var(--color-text-secondary)' }}>
              名称 *
            </label>
            <input
              value={createName}
              onChange={(e) => setCreateName(e.target.value)}
              placeholder="例如：产品文档、技术手册"
              className="w-full px-4 py-2.5 rounded-lg text-sm"
              style={{ background: 'var(--color-bg-tertiary)', border: '1px solid var(--color-border)', color: 'var(--color-text-primary)' }}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5" style={{ color: 'var(--color-text-secondary)' }}>
              描述（可选）
            </label>
            <textarea
              value={createDesc}
              onChange={(e) => setCreateDesc(e.target.value)}
              placeholder="简要描述这个知识库的用途..."
              rows={3}
              className="w-full px-4 py-2.5 rounded-lg text-sm resize-none"
              style={{ background: 'var(--color-bg-tertiary)', border: '1px solid var(--color-border)', color: 'var(--color-text-primary)' }}
            />
          </div>
        </div>
      </Modal>

      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="确认删除"
        footer={
          <>
            <button
              onClick={() => setDeleteOpen(false)}
              className="px-4 py-2 rounded-lg text-sm"
              style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)', border: '1px solid var(--color-border)', cursor: 'pointer' }}
            >
              取消
            </button>
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="px-4 py-2 rounded-lg text-sm font-medium"
              style={{ background: 'var(--color-danger)', color: '#fff', border: 'none', cursor: deleting ? 'not-allowed' : 'pointer' }}
            >
              {deleting ? '删除中...' : '确认删除'}
            </button>
          </>
        }
      >
        <p style={{ color: 'var(--color-text-secondary)' }}>
          确定要删除知识库 <strong style={{ color: 'var(--color-text-primary)' }}>{deleteKb?.name}</strong> 吗？
          此操作不可恢复，所有文档和向量数据都将被删除。
        </p>
      </Modal>

      <ToastContainer toasts={toasts} onRemove={remove} />
    </div>
  );
}
