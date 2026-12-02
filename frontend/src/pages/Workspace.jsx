import { useEffect, useMemo, useState } from 'react';
import {
  Bookmark, BookmarkCheck, Download, FileText, Folder, FolderPlus,
  LibraryBig, Loader2, Plus, Search, Send, StickyNote, Tag, Trash2, X,
} from 'lucide-react';
import {
  createResearchFolder, createResearchItem, deleteResearchFolder,
  deleteResearchItem, exportResearchFolder, listResearchFolders,
  listResearchItems, updateResearchItem,
} from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';

function errorMessage(error, fallback) {
  return error?.response?.data?.detail || error?.message || fallback;
}

function sourceLabel(source) {
  return source.case_name || source.act_name || source.title || source.location || 'Saved source';
}

function itemLabel(item) {
  return {
    case_research: 'Case research',
    case_comparison: 'Case comparison',
    legal_provision: 'Legal provision',
    document_analysis: 'Document analysis',
    research_note: 'Research note',
  }[item.item_type] || 'Saved research';
}

export default function Workspace() {
  const [folders, setFolders] = useState([]);
  const [items, setItems] = useState([]);
  const [selectedItem, setSelectedItem] = useState(null);
  const [activeFolder, setActiveFolder] = useState('all');
  const [search, setSearch] = useState('');
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [newFolder, setNewFolder] = useState('');
  const [creatingFolder, setCreatingFolder] = useState(false);
  const [showNewNote, setShowNewNote] = useState(false);
  const [newNote, setNewNote] = useState({ title: '', content: '', tags: '', folder_id: '' });
  const [savingNote, setSavingNote] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editData, setEditData] = useState({ title: '', note: '', tags: '', folder_id: '' });
  const [savingEdit, setSavingEdit] = useState(false);
  const [exporting, setExporting] = useState('');

  const loadWorkspace = async () => {
    setLoading(true);
    setError('');
    try {
      const [nextFolders, nextItems] = await Promise.all([listResearchFolders(), listResearchItems()]);
      setFolders(nextFolders);
      setItems(nextItems);
      setSelectedItem((current) => nextItems.find((item) => item.item_id === current?.item_id) || nextItems[0] || null);
    } catch (loadError) {
      setError(errorMessage(loadError, 'Could not load your research workspace.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWorkspace();
  }, []);

  const visibleItems = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return items.filter((item) => {
      const inFolder = activeFolder === 'all'
        || (activeFolder === 'unfiled' ? !item.folder_id : item.folder_id === activeFolder);
      const inBookmarks = !bookmarkedOnly || item.bookmarked;
      const searchable = [item.title, item.content, item.note, ...item.tags].join(' ').toLowerCase();
      return inFolder && inBookmarks && (!needle || searchable.includes(needle));
    });
  }, [activeFolder, bookmarkedOnly, items, search]);

  const startEditing = () => {
    if (!selectedItem) return;
    setEditData({
      title: selectedItem.title,
      note: selectedItem.note || '',
      tags: selectedItem.tags.join(', '),
      folder_id: selectedItem.folder_id || '',
    });
    setEditing(true);
  };

  const createFolder = async (event) => {
    event?.preventDefault();
    if (!newFolder.trim()) return;
    setCreatingFolder(true);
    setError('');
    try {
      const folder = await createResearchFolder(newFolder.trim());
      setFolders((current) => [...current, folder].sort((a, b) => a.name.localeCompare(b.name)));
      setNewFolder('');
      setActiveFolder(folder.folder_id);
    } catch (folderError) {
      setError(errorMessage(folderError, 'Could not create the folder.'));
    } finally {
      setCreatingFolder(false);
    }
  };

  const removeFolder = async (folder) => {
    if (!window.confirm(`Delete “${folder.name}”? Its saved research will stay in Unfiled research.`)) return;
    try {
      await deleteResearchFolder(folder.folder_id);
      if (activeFolder === folder.folder_id) setActiveFolder('unfiled');
      await loadWorkspace();
    } catch (deleteError) {
      setError(errorMessage(deleteError, 'Could not delete the folder.'));
    }
  };

  const saveNewNote = async (event) => {
    event.preventDefault();
    if (!newNote.title.trim() || !newNote.content.trim()) return;
    setSavingNote(true);
    setError('');
    try {
      const item = await createResearchItem({
        title: newNote.title.trim(),
        content: newNote.content.trim(),
        item_type: 'research_note',
        sources: [],
        folder_id: newNote.folder_id || (activeFolder !== 'all' && activeFolder !== 'unfiled' ? activeFolder : null),
        tags: newNote.tags.split(',').map((tag) => tag.trim()).filter(Boolean),
        note: '',
        bookmarked: true,
      });
      setItems((current) => [item, ...current]);
      setSelectedItem(item);
      setShowNewNote(false);
      setNewNote({ title: '', content: '', tags: '', folder_id: '' });
      setFolders(await listResearchFolders());
    } catch (noteError) {
      setError(errorMessage(noteError, 'Could not save the research note.'));
    } finally {
      setSavingNote(false);
    }
  };

  const saveItemEdits = async (event) => {
    event.preventDefault();
    if (!selectedItem || !editData.title.trim()) return;
    setSavingEdit(true);
    setError('');
    try {
      const updated = await updateResearchItem(selectedItem.item_id, {
        title: editData.title.trim(),
        note: editData.note.trim(),
        tags: editData.tags.split(',').map((tag) => tag.trim()).filter(Boolean),
        folder_id: editData.folder_id || null,
      });
      setItems((current) => current.map((item) => item.item_id === updated.item_id ? updated : item));
      setSelectedItem(updated);
      setEditing(false);
      setFolders(await listResearchFolders());
    } catch (editError) {
      setError(errorMessage(editError, 'Could not update this research item.'));
    } finally {
      setSavingEdit(false);
    }
  };

  const toggleBookmark = async () => {
    if (!selectedItem) return;
    try {
      const updated = await updateResearchItem(selectedItem.item_id, { bookmarked: !selectedItem.bookmarked });
      setItems((current) => current.map((item) => item.item_id === updated.item_id ? updated : item));
      setSelectedItem(updated);
    } catch (bookmarkError) {
      setError(errorMessage(bookmarkError, 'Could not update the bookmark.'));
    }
  };

  const removeItem = async () => {
    if (!selectedItem || !window.confirm(`Remove “${selectedItem.title}” from your workspace?`)) return;
    try {
      await deleteResearchItem(selectedItem.item_id);
      setItems((current) => current.filter((item) => item.item_id !== selectedItem.item_id));
      setSelectedItem((current) => current?.item_id === selectedItem.item_id ? null : current);
      setFolders(await listResearchFolders());
    } catch (deleteError) {
      setError(errorMessage(deleteError, 'Could not remove this research item.'));
    }
  };

  const downloadFolder = async (format) => {
    if (activeFolder === 'all' || activeFolder === 'unfiled') return;
    setExporting(format);
    setError('');
    try {
      const blob = await exportResearchFolder(activeFolder, format);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      const folder = folders.find((item) => item.folder_id === activeFolder);
      link.href = url;
      link.download = `${folder?.name || 'research'}_research.${format}`.replace(/\s+/g, '_');
      link.click();
      window.URL.revokeObjectURL(url);
    } catch (exportError) {
      setError(errorMessage(exportError, 'Could not export this folder.'));
    } finally {
      setExporting('');
    }
  };

  const activeFolderName = activeFolder === 'all'
    ? 'All saved research'
    : activeFolder === 'unfiled'
      ? 'Unfiled research'
      : folders.find((folder) => folder.folder_id === activeFolder)?.name || 'Research folder';

  return (
    <div className="min-h-screen bg-surface py-10 px-4">
      <div className="max-w-7xl mx-auto">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-5 mb-8 animate-slide-up">
          <div>
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-600 mb-4 shadow-[0_0_20px_rgba(245,158,11,0.25)]"><LibraryBig className="h-6 w-6 text-white" /></div>
            <h1 className="text-3xl font-bold text-white">Research Workspace</h1>
            <p className="text-slate-400 mt-2 text-sm">Save legal research, organize folders, and keep private notes with source links.</p>
          </div>
          <Button onClick={() => setShowNewNote(true)} className="bg-amber-600 hover:bg-amber-500 self-start sm:self-auto"><Plus className="h-4 w-4" /> New research note</Button>
        </div>

        {error && <Card className="mb-5 border-red-500/20 bg-red-500/5 p-4"><p className="text-sm text-red-400">{error}</p></Card>}

        {showNewNote && (
          <Card className="mb-6 p-5 animate-slide-up border-amber-500/20">
            <div className="flex items-center justify-between gap-3"><div><h2 className="text-base font-semibold text-slate-100">New research note</h2><p className="text-xs text-slate-500 mt-1">Create a private note without running a search.</p></div><button type="button" onClick={() => setShowNewNote(false)} className="p-2 text-slate-500 hover:text-slate-200"><X className="h-4 w-4" /></button></div>
            <form onSubmit={saveNewNote} className="grid md:grid-cols-2 gap-4 mt-5">
              <div className="space-y-4"><Input value={newNote.title} onChange={(event) => setNewNote((current) => ({ ...current, title: event.target.value }))} placeholder="Research note title" /><Input value={newNote.tags} onChange={(event) => setNewNote((current) => ({ ...current, tags: event.target.value }))} placeholder="Tags, separated by commas" /><select value={newNote.folder_id} onChange={(event) => setNewNote((current) => ({ ...current, folder_id: event.target.value }))} className="w-full rounded-xl border border-surface-border bg-surface-raised px-3 py-2.5 text-sm text-slate-200 outline-none focus:border-amber-500"><option value="">Use current folder or keep unfiled</option>{folders.map((folder) => <option value={folder.folder_id} key={folder.folder_id}>{folder.name}</option>)}</select></div>
              <textarea value={newNote.content} onChange={(event) => setNewNote((current) => ({ ...current, content: event.target.value }))} rows={6} placeholder="Write your research note here..." className="w-full resize-y rounded-xl border border-surface-border bg-surface-raised px-3 py-2.5 text-sm text-slate-200 placeholder:text-slate-600 outline-none focus:border-amber-500" />
              <div className="md:col-span-2 flex justify-end"><Button type="submit" disabled={savingNote || !newNote.title.trim() || !newNote.content.trim()}>{savingNote ? <><Loader2 className="h-4 w-4 animate-spin" /> Saving...</> : <><StickyNote className="h-4 w-4" /> Save note</>}</Button></div>
            </form>
          </Card>
        )}

        <div className="grid lg:grid-cols-[17rem_minmax(0,1fr)_minmax(0,1.35fr)] gap-5">
          <aside className="space-y-4">
            <Card className="p-4">
              <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2"><Folder className="h-4 w-4 text-amber-400" />Folders</h2>
              <button type="button" onClick={() => setActiveFolder('all')} className={`mt-3 w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl text-sm transition-colors ${activeFolder === 'all' ? 'bg-amber-500/10 text-amber-300' : 'text-slate-400 hover:bg-surface-raised hover:text-slate-200'}`}><span>All saved research</span><span className="text-xs">{items.length}</span></button>
              <button type="button" onClick={() => setActiveFolder('unfiled')} className={`w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl text-sm transition-colors ${activeFolder === 'unfiled' ? 'bg-amber-500/10 text-amber-300' : 'text-slate-400 hover:bg-surface-raised hover:text-slate-200'}`}><span>Unfiled research</span><span className="text-xs">{items.filter((item) => !item.folder_id).length}</span></button>
              <div className="mt-2 pt-2 border-t border-surface-border space-y-1">
                {folders.map((folder) => <div key={folder.folder_id} className={`group flex items-center rounded-xl transition-colors ${activeFolder === folder.folder_id ? 'bg-amber-500/10' : 'hover:bg-surface-raised'}`}><button type="button" onClick={() => setActiveFolder(folder.folder_id)} className={`min-w-0 flex-1 text-left flex items-center justify-between gap-2 px-3 py-2.5 text-sm ${activeFolder === folder.folder_id ? 'text-amber-300' : 'text-slate-400'}`}><span className="truncate">{folder.name}</span><span className="text-xs text-slate-600">{folder.item_count}</span></button><button type="button" onClick={() => removeFolder(folder)} className="opacity-0 group-hover:opacity-100 p-2 text-slate-600 hover:text-red-400 transition-opacity" aria-label={`Delete ${folder.name}`}><Trash2 className="h-3.5 w-3.5" /></button></div>)}
              </div>
              <form onSubmit={createFolder} className="flex gap-2 mt-3 pt-3 border-t border-surface-border"><input value={newFolder} onChange={(event) => setNewFolder(event.target.value)} placeholder="New folder" className="min-w-0 flex-1 rounded-lg border border-surface-border bg-surface px-2.5 py-2 text-xs text-slate-200 placeholder:text-slate-600 outline-none focus:border-amber-500" /><Button type="submit" size="sm" variant="secondary" className="px-2.5" disabled={!newFolder.trim() || creatingFolder}>{creatingFolder ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FolderPlus className="h-3.5 w-3.5" />}</Button></form>
            </Card>

            <Card className="p-4"><p className="text-xs text-slate-500 leading-relaxed">Saved research remains separate from the shared legal corpus. It is never used to answer another user's query.</p></Card>
          </aside>

          <section className="space-y-4 min-w-0">
            <Card className="p-4"><h2 className="text-sm font-semibold text-slate-200 truncate">{activeFolderName}</h2><div className="flex gap-2 mt-3"><div className="relative flex-1"><Search className="h-3.5 w-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-600" /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search saved research" className="w-full rounded-xl border border-surface-border bg-surface-raised py-2.5 pl-8 pr-3 text-xs text-slate-200 placeholder:text-slate-600 outline-none focus:border-amber-500" /></div><button type="button" onClick={() => setBookmarkedOnly((value) => !value)} className={`rounded-xl border px-3 text-xs transition-colors ${bookmarkedOnly ? 'border-amber-500/50 bg-amber-500/10 text-amber-300' : 'border-surface-border text-slate-500 hover:text-slate-300'}`}><Bookmark className="h-3.5 w-3.5" /></button></div></Card>
            {activeFolder !== 'all' && activeFolder !== 'unfiled' && <Card className="p-3 flex flex-wrap items-center justify-between gap-2"><p className="text-xs text-slate-500">Export this folder, including notes and saved source links.</p><div className="flex gap-2"><Button onClick={() => downloadFolder('docx')} size="sm" variant="secondary" disabled={Boolean(exporting)}>{exporting === 'docx' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />} DOCX</Button><Button onClick={() => downloadFolder('pdf')} size="sm" variant="secondary" disabled={Boolean(exporting)}>{exporting === 'pdf' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />} PDF</Button></div></Card>}
            <Card className="overflow-hidden">
              {loading ? <div className="p-8 flex items-center justify-center gap-3 text-sm text-slate-400"><Loader2 className="h-5 w-5 text-amber-400 animate-spin" />Loading your workspace...</div> : visibleItems.length ? <div className="divide-y divide-surface-border">{visibleItems.map((item) => <button type="button" key={item.item_id} onClick={() => { setSelectedItem(item); setEditing(false); }} className={`w-full text-left p-4 transition-colors ${selectedItem?.item_id === item.item_id ? 'bg-amber-500/10' : 'hover:bg-surface-raised/70'}`}><div className="flex items-start gap-2"><FileText className="h-4 w-4 text-amber-400 mt-0.5 flex-shrink-0" /><div className="min-w-0 flex-1"><div className="flex items-center gap-2"><p className="text-sm font-medium text-slate-200 truncate">{item.title}</p>{item.bookmarked && <BookmarkCheck className="h-3.5 w-3.5 text-amber-400 flex-shrink-0" />}</div><p className="text-xs text-slate-500 mt-1">{itemLabel(item)} · {new Date(item.updated_at).toLocaleDateString()}</p>{item.tags.length > 0 && <p className="text-xs text-amber-300/70 mt-1 truncate">{item.tags.join(' · ')}</p>}</div></div></button>)}</div> : <div className="p-8 text-center"><LibraryBig className="h-7 w-7 text-slate-600 mx-auto" /><p className="text-sm text-slate-400 mt-3">No saved research here yet.</p><p className="text-xs text-slate-600 mt-1">Save a Search, Comparison, Article result, or document analysis.</p></div>}
            </Card>
          </section>

          <section className="min-w-0">
            {selectedItem ? (
              <Card className="min-h-[34rem] animate-slide-up">
                <div className="p-5 border-b border-surface-border flex items-start justify-between gap-3"><div className="min-w-0"><p className="text-xs text-amber-400 font-medium">{itemLabel(selectedItem)}</p><h2 className="text-lg font-semibold text-slate-100 mt-1 truncate">{selectedItem.title}</h2><p className="text-xs text-slate-500 mt-1">Saved {new Date(selectedItem.created_at).toLocaleString()}</p></div><div className="flex gap-1"><button type="button" onClick={toggleBookmark} className={`p-2 rounded-lg transition-colors ${selectedItem.bookmarked ? 'text-amber-400 bg-amber-500/10' : 'text-slate-500 hover:text-amber-300 hover:bg-surface-raised'}`} aria-label="Toggle bookmark"><Bookmark className="h-4 w-4" fill={selectedItem.bookmarked ? 'currentColor' : 'none'} /></button><button type="button" onClick={startEditing} className="p-2 rounded-lg text-slate-500 hover:text-slate-200 hover:bg-surface-raised" aria-label="Edit item"><StickyNote className="h-4 w-4" /></button><button type="button" onClick={removeItem} className="p-2 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10" aria-label="Delete item"><Trash2 className="h-4 w-4" /></button></div></div>
                {editing ? <form onSubmit={saveItemEdits} className="p-5 space-y-4"><Input value={editData.title} onChange={(event) => setEditData((current) => ({ ...current, title: event.target.value }))} placeholder="Title" /><select value={editData.folder_id} onChange={(event) => setEditData((current) => ({ ...current, folder_id: event.target.value }))} className="w-full rounded-xl border border-surface-border bg-surface-raised px-3 py-2.5 text-sm text-slate-200 outline-none focus:border-amber-500"><option value="">Unfiled research</option>{folders.map((folder) => <option value={folder.folder_id} key={folder.folder_id}>{folder.name}</option>)}</select><Input value={editData.tags} onChange={(event) => setEditData((current) => ({ ...current, tags: event.target.value }))} placeholder="Tags, separated by commas" /><textarea value={editData.note} onChange={(event) => setEditData((current) => ({ ...current, note: event.target.value }))} rows={5} placeholder="Your private note" className="w-full resize-y rounded-xl border border-surface-border bg-surface-raised px-3 py-2.5 text-sm text-slate-200 placeholder:text-slate-600 outline-none focus:border-amber-500" /><div className="flex justify-end gap-2"><Button type="button" variant="ghost" onClick={() => setEditing(false)}>Cancel</Button><Button type="submit" disabled={savingEdit || !editData.title.trim()}>{savingEdit ? <><Loader2 className="h-4 w-4 animate-spin" />Saving...</> : <><Send className="h-4 w-4" />Save changes</>}</Button></div></form> : <div className="p-5"><div className="flex flex-wrap gap-2 mb-5">{selectedItem.tags.map((tag) => <span key={tag} className="inline-flex items-center gap-1 rounded-lg border border-amber-500/20 bg-amber-500/5 px-2 py-1 text-xs text-amber-300"><Tag className="h-3 w-3" />{tag}</span>)}</div>{selectedItem.note && <div className="mb-6 rounded-xl border border-surface-border bg-surface-raised/60 p-4"><p className="text-xs font-semibold text-slate-400 mb-2">PRIVATE NOTE</p><p className="text-sm text-slate-300 whitespace-pre-wrap">{selectedItem.note}</p></div>}<div className="prose prose-invert prose-sm max-w-none"><MarkdownRenderer content={selectedItem.content} /></div>{selectedItem.sources.length > 0 && <div className="mt-7 pt-5 border-t border-surface-border"><h3 className="text-sm font-semibold text-slate-300 mb-3">Saved source links</h3><div className="space-y-2">{selectedItem.sources.map((source, index) => <div key={`${source.url || source.location || 'source'}-${index}`} className="rounded-xl border border-surface-border bg-surface-raised/50 p-3"><p className="text-xs font-medium text-slate-200">{sourceLabel(source)}</p>{source.url && <a href={source.url} target="_blank" rel="noreferrer" className="block text-xs text-primary-400 hover:text-primary-300 truncate mt-1">{source.url}</a>}{source.excerpt && <p className="text-xs text-slate-500 mt-2 leading-relaxed">{source.excerpt}</p>}</div>)}</div></div>}</div>}
              </Card>
            ) : <Card className="min-h-[34rem] flex flex-col items-center justify-center text-center p-8"><div className="w-16 h-16 rounded-2xl bg-surface-raised flex items-center justify-center"><LibraryBig className="h-7 w-7 text-slate-600" /></div><p className="text-slate-300 font-medium mt-4">Your research, in one place</p><p className="text-sm text-slate-600 mt-1 max-w-sm">Select a saved result, or save research from Search, Compare, Articles, or Documents.</p></Card>}
          </section>
        </div>
      </div>
    </div>
  );
}
