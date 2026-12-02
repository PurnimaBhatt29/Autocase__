import { useState } from 'react';
import { BookmarkPlus, Check, FolderPlus, Loader2, X } from 'lucide-react';
import {
  createResearchFolder, createResearchItem, listResearchFolders,
} from '@/services/api';
import Button from '@/components/Button';
import { cn } from '@/utils/cn';

function getError(error, fallback) {
  return error?.response?.data?.detail || error?.message || fallback;
}

export default function SaveToWorkspaceButton({
  title,
  content,
  itemType = 'research',
  sources = [],
  disabled = false,
  className,
}) {
  const [open, setOpen] = useState(false);
  const [folders, setFolders] = useState([]);
  const [folderId, setFolderId] = useState('');
  const [tags, setTags] = useState('');
  const [note, setNote] = useState('');
  const [newFolder, setNewFolder] = useState('');
  const [loadingFolders, setLoadingFolders] = useState(false);
  const [saving, setSaving] = useState(false);
  const [creatingFolder, setCreatingFolder] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  const openWorkspaceSave = async () => {
    if (open) {
      setOpen(false);
      return;
    }
    setOpen(true);
    setError('');
    setLoadingFolders(true);
    try {
      setFolders(await listResearchFolders());
    } catch (loadError) {
      setError(getError(loadError, 'Could not load your folders.'));
    } finally {
      setLoadingFolders(false);
    }
  };

  const addFolder = async () => {
    if (!newFolder.trim()) return;
    setCreatingFolder(true);
    setError('');
    try {
      const folder = await createResearchFolder(newFolder.trim());
      setFolders((current) => [...current, folder].sort((a, b) => a.name.localeCompare(b.name)));
      setFolderId(folder.folder_id);
      setNewFolder('');
    } catch (folderError) {
      setError(getError(folderError, 'Could not create the folder.'));
    } finally {
      setCreatingFolder(false);
    }
  };

  const save = async () => {
    if (!title?.trim() || !content?.trim()) return;
    setSaving(true);
    setError('');
    try {
      await createResearchItem({
        title: title.trim(),
        content,
        item_type: itemType,
        sources,
        folder_id: folderId || null,
        tags: tags.split(',').map((tag) => tag.trim()).filter(Boolean),
        note: note.trim(),
        bookmarked: true,
      });
      setSaved(true);
      setTimeout(() => {
        setOpen(false);
        setSaved(false);
        setTags('');
        setNote('');
        setFolderId('');
      }, 900);
    } catch (saveError) {
      setError(getError(saveError, 'Could not save this research.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={cn('relative', className)}>
      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={openWorkspaceSave}
        disabled={disabled || !title?.trim() || !content?.trim()}
      >
        {saved ? <><Check className="h-3.5 w-3.5" /> Saved</> : <><BookmarkPlus className="h-3.5 w-3.5" /> Save</>}
      </Button>

      {open && (
        <div className="absolute right-0 top-full mt-2 z-30 w-[min(22rem,calc(100vw-2rem))] rounded-2xl border border-surface-border bg-surface-card shadow-card p-4 animate-slide-up">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-slate-100">Save to research workspace</p>
              <p className="text-xs text-slate-500 mt-0.5">Private to your account</p>
            </div>
            <button type="button" onClick={() => setOpen(false)} className="p-1.5 text-slate-500 hover:text-slate-200 rounded-lg hover:bg-surface-raised" aria-label="Close save panel">
              <X className="h-4 w-4" />
            </button>
          </div>

          <label className="block text-xs text-slate-400 mt-4 mb-1.5">Folder</label>
          <select value={folderId} onChange={(event) => setFolderId(event.target.value)} disabled={loadingFolders || saving} className="w-full rounded-xl border border-surface-border bg-surface-raised px-3 py-2.5 text-sm text-slate-200 outline-none focus:border-primary-500">
            <option value="">Unfiled research</option>
            {folders.map((folder) => <option key={folder.folder_id} value={folder.folder_id}>{folder.name}</option>)}
          </select>

          <div className="flex gap-2 mt-2">
            <input value={newFolder} onChange={(event) => setNewFolder(event.target.value)} onKeyDown={(event) => event.key === 'Enter' && (event.preventDefault(), addFolder())} disabled={saving || creatingFolder} placeholder="New folder name" className="min-w-0 flex-1 rounded-xl border border-surface-border bg-surface px-3 py-2 text-xs text-slate-200 placeholder:text-slate-600 outline-none focus:border-primary-500" />
            <Button type="button" size="sm" variant="secondary" onClick={addFolder} disabled={!newFolder.trim() || saving || creatingFolder} className="px-2.5">
              {creatingFolder ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FolderPlus className="h-3.5 w-3.5" />}
            </Button>
          </div>

          <label className="block text-xs text-slate-400 mt-3 mb-1.5">Tags</label>
          <input value={tags} onChange={(event) => setTags(event.target.value)} disabled={saving} placeholder="e.g. Article 21, privacy" className="w-full rounded-xl border border-surface-border bg-surface px-3 py-2 text-xs text-slate-200 placeholder:text-slate-600 outline-none focus:border-primary-500" />

          <label className="block text-xs text-slate-400 mt-3 mb-1.5">Private note</label>
          <textarea value={note} onChange={(event) => setNote(event.target.value)} disabled={saving} rows={3} placeholder="Why is this research useful?" className="w-full resize-none rounded-xl border border-surface-border bg-surface px-3 py-2 text-xs text-slate-200 placeholder:text-slate-600 outline-none focus:border-primary-500" />

          {error && <p className="mt-3 text-xs text-red-400">{error}</p>}
          <Button type="button" onClick={save} disabled={saving || loadingFolders} className="w-full mt-4">
            {saving ? <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Saving...</> : <><BookmarkPlus className="h-3.5 w-3.5" /> Save research</>}
          </Button>
        </div>
      )}
    </div>
  );
}
