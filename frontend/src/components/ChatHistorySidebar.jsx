/**
 * ChatHistorySidebar — Feature 2
 * Displays past chat sessions. Click to reload, rename, delete, search.
 */
import { useState, useEffect } from 'react';
import { MessageSquare, Plus, Pencil, Trash2, Search, Check, X, Loader2, ChevronLeft, ChevronRight } from 'lucide-react';
import { listSessions, deleteSession, renameSession, createSession } from '@/services/api';
import { cn } from '@/utils/cn';

export default function ChatHistorySidebar({
  userId,
  activeSessionId,
  onSelectSession,
  onNewChat,
  collapsed,
  onToggle,
}) {
  const [sessions, setSessions]   = useState([]);
  const [search, setSearch]       = useState('');
  const [loading, setLoading]     = useState(false);
  const [renamingId, setRenamingId] = useState(null);
  const [renameValue, setRenameValue] = useState('');
  const [deletingId, setDeletingId]  = useState(null);

  useEffect(() => {
    if (userId) loadSessions();
  }, [userId]);

  const loadSessions = async () => {
    setLoading(true);
    try {
      const data = await listSessions(userId);
      setSessions(data);
    } catch {
      /* non-fatal */
    } finally {
      setLoading(false);
    }
  };

  const handleNew = async () => {
    try {
      const session = await createSession(userId, 'New Chat');
      if (session) {
        setSessions(prev => [session, ...prev]);
        onNewChat?.(session);
      }
    } catch {
      /* fallback: just clear chat without session */
      onNewChat?.(null);
    }
  };

  const handleDelete = async (e, session) => {
    e.stopPropagation();
    if (!confirm(`Delete "${session.title}"?`)) return;
    setDeletingId(session.id);
    try {
      await deleteSession(session.id, userId);
      setSessions(prev => prev.filter(s => s.id !== session.id));
      if (activeSessionId === session.id) onNewChat?.(null);
    } catch {
      /* non-fatal */
    } finally {
      setDeletingId(null);
    }
  };

  const startRename = (e, session) => {
    e.stopPropagation();
    setRenamingId(session.id);
    setRenameValue(session.title);
  };

  const commitRename = async (session) => {
    if (!renameValue.trim()) { setRenamingId(null); return; }
    try {
      await renameSession(session.id, userId, renameValue.trim());
      setSessions(prev => prev.map(s =>
        s.id === session.id ? { ...s, title: renameValue.trim() } : s
      ));
    } catch { /* non-fatal */ }
    setRenamingId(null);
  };

  const filtered = sessions.filter(s =>
    s.title.toLowerCase().includes(search.toLowerCase())
  );

  // ── Collapsed state ──────────────────────────────────────────────────────
  if (collapsed) {
    return (
      <div className="flex flex-col items-center py-3 w-12 border-r border-surface-border bg-surface-card">
        <button
          onClick={onToggle}
          className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-surface-raised transition-colors"
          title="Open history"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
        <button
          onClick={handleNew}
          className="mt-2 p-2 rounded-lg text-slate-400 hover:text-primary-400 hover:bg-surface-raised transition-colors"
          title="New chat"
        >
          <Plus className="h-4 w-4" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col w-64 border-r border-surface-border bg-surface-card flex-shrink-0">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-3 border-b border-surface-border">
        <span className="text-xs font-semibold text-slate-300 uppercase tracking-wide">History</span>
        <div className="flex items-center gap-1">
          <button
            onClick={handleNew}
            className="p-1.5 rounded-lg text-slate-400 hover:text-primary-400 hover:bg-surface-raised transition-colors"
            title="New chat"
          >
            <Plus className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={onToggle}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-surface-raised transition-colors"
            title="Collapse"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Search */}
      <div className="px-3 py-2 border-b border-surface-border">
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3 w-3 text-slate-500 pointer-events-none" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search chats..."
            className="w-full bg-surface-raised text-xs text-slate-300 placeholder-slate-600 border border-surface-border rounded-lg pl-7 pr-3 py-1.5 focus:outline-none focus:ring-1 focus:ring-primary-500/40 transition-all"
          />
        </div>
      </div>

      {/* Session list */}
      <div className="flex-1 overflow-y-auto py-1">
        {loading && (
          <div className="flex justify-center py-4">
            <Loader2 className="h-4 w-4 text-slate-500 animate-spin" />
          </div>
        )}

        {!loading && filtered.length === 0 && (
          <p className="text-xs text-slate-600 text-center py-6 px-3">
            {search ? 'No matching chats.' : 'No history yet. Start chatting!'}
          </p>
        )}

        {filtered.map((session) => (
          <div
            key={session.id}
            onClick={() => onSelectSession?.(session)}
            className={cn(
              'group flex items-center gap-2 px-3 py-2.5 cursor-pointer transition-all',
              activeSessionId === session.id
                ? 'bg-primary-600/15 border-r-2 border-primary-500'
                : 'hover:bg-surface-raised/60'
            )}
          >
            <MessageSquare className="h-3.5 w-3.5 text-slate-500 flex-shrink-0" />

            {renamingId === session.id ? (
              <div className="flex-1 flex items-center gap-1" onClick={e => e.stopPropagation()}>
                <input
                  autoFocus
                  value={renameValue}
                  onChange={e => setRenameValue(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter') commitRename(session);
                    if (e.key === 'Escape') setRenamingId(null);
                  }}
                  className="flex-1 text-xs bg-surface-raised border border-primary-500/40 text-slate-100 rounded px-1.5 py-0.5 focus:outline-none"
                />
                <button onClick={() => commitRename(session)} className="text-emerald-400 hover:text-emerald-300">
                  <Check className="h-3 w-3" />
                </button>
                <button onClick={() => setRenamingId(null)} className="text-slate-500 hover:text-slate-300">
                  <X className="h-3 w-3" />
                </button>
              </div>
            ) : (
              <>
                <span className="flex-1 text-xs text-slate-300 truncate" title={session.title}>
                  {session.title}
                </span>
                <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={(e) => startRename(e, session)}
                    className="p-1 rounded hover:bg-surface-muted text-slate-500 hover:text-slate-300"
                    title="Rename"
                  >
                    <Pencil className="h-2.5 w-2.5" />
                  </button>
                  <button
                    onClick={(e) => handleDelete(e, session)}
                    disabled={deletingId === session.id}
                    className="p-1 rounded hover:bg-red-500/20 text-slate-500 hover:text-red-400"
                    title="Delete"
                  >
                    {deletingId === session.id
                      ? <Loader2 className="h-2.5 w-2.5 animate-spin" />
                      : <Trash2 className="h-2.5 w-2.5" />
                    }
                  </button>
                </div>
              </>
            )}
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="px-3 py-2 border-t border-surface-border">
        <p className="text-xs text-slate-600 text-center">
          {sessions.length} conversation{sessions.length !== 1 ? 's' : ''}
        </p>
      </div>
    </div>
  );
}
