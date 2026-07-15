/**
 * PDFUploadPanel — Feature 1
 * Handles PDF upload, progress display, listing, and deletion.
 * Designed to sit above the chat input area.
 */
import { useState, useRef, useEffect } from 'react';
import { Upload, FileText, Trash2, CheckCircle2, AlertCircle, Loader2, X, ChevronDown, ChevronUp } from 'lucide-react';
import { uploadPDF, deletePDF, listPDFs } from '@/services/api';
import Button from '@/components/Button';
import { cn } from '@/utils/cn';

const MAX_SIZE_MB = 20;

export default function PDFUploadPanel({ onUploadSuccess }) {
  const [pdfs, setPdfs]             = useState([]);
  const [uploading, setUploading]   = useState(false);
  const [progress, setProgress]     = useState(0);
  const [error, setError]           = useState('');
  const [success, setSuccess]       = useState('');
  const [collapsed, setCollapsed]   = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const fileInputRef = useRef(null);

  // Load existing PDFs on mount
  useEffect(() => {
    loadPDFs();
  }, []);

  const loadPDFs = async () => {
    try {
      const list = await listPDFs();
      setPdfs(list);
    } catch {
      /* non-fatal */
    }
  };

  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = '';

    // Client-side validation
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files are accepted.');
      return;
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setError(`File exceeds ${MAX_SIZE_MB} MB limit.`);
      return;
    }

    setError('');
    setSuccess('');
    setUploading(true);
    setProgress(0);

    try {
      const result = await uploadPDF(file, (evt) => {
        if (evt.total) setProgress(Math.round((evt.loaded / evt.total) * 100));
      });
      setSuccess(`✓ "${result.filename}" — ${result.chunks_stored} chunks indexed from ${result.pages_extracted} pages.`);
      await loadPDFs();
      onUploadSuccess?.(result);
    } catch (err) {
      const msg = err?.response?.data?.detail || 'Upload failed. Please try again.';
      setError(msg);
    } finally {
      setUploading(false);
      setProgress(0);
    }
  };

  const handleDelete = async (docId, filename) => {
    if (!confirm(`Remove "${filename}" and all its indexed chunks?`)) return;
    setDeletingId(docId);
    try {
      await deletePDF(docId);
      setPdfs(p => p.filter(x => x.doc_id !== docId));
      setSuccess(`"${filename}" removed.`);
    } catch {
      setError('Failed to delete. Please try again.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="border border-surface-border rounded-xl bg-surface-raised/60 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setCollapsed(c => !c)}
        className="w-full flex items-center justify-between px-4 py-2.5 hover:bg-surface-raised/80 transition-colors"
      >
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-primary-400" />
          <span className="text-xs font-semibold text-slate-300">
            PDF Documents {pdfs.length > 0 && <span className="text-primary-400">({pdfs.length})</span>}
          </span>
        </div>
        {collapsed ? <ChevronDown className="h-3.5 w-3.5 text-slate-500" /> : <ChevronUp className="h-3.5 w-3.5 text-slate-500" />}
      </button>

      {!collapsed && (
        <div className="px-4 pb-3 space-y-2.5">
          {/* Upload button */}
          <div className="flex items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf"
              className="hidden"
              onChange={handleFileSelect}
            />
            <Button
              variant="outline"
              size="sm"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="gap-1.5 text-xs"
            >
              {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
              {uploading ? `Uploading ${progress}%` : 'Upload PDF'}
            </Button>
            <span className="text-xs text-slate-600">Max {MAX_SIZE_MB} MB · PDF only</span>
          </div>

          {/* Progress bar */}
          {uploading && (
            <div className="w-full bg-surface-border rounded-full h-1.5 overflow-hidden">
              <div
                className="h-full bg-primary-500 transition-all duration-300 rounded-full"
                style={{ width: `${progress}%` }}
              />
            </div>
          )}

          {/* Messages */}
          {error && (
            <div className="flex items-center gap-2 text-xs text-red-400 bg-red-500/10 border border-red-500/20 px-3 py-2 rounded-lg animate-fade-in">
              <AlertCircle className="h-3.5 w-3.5 flex-shrink-0" />
              <span>{error}</span>
              <button onClick={() => setError('')} className="ml-auto">
                <X className="h-3 w-3" />
              </button>
            </div>
          )}
          {success && (
            <div className="flex items-center gap-2 text-xs text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-3 py-2 rounded-lg animate-fade-in">
              <CheckCircle2 className="h-3.5 w-3.5 flex-shrink-0" />
              <span className="flex-1">{success}</span>
              <button onClick={() => setSuccess('')} className="ml-auto">
                <X className="h-3 w-3" />
              </button>
            </div>
          )}

          {/* PDF list */}
          {pdfs.length > 0 && (
            <div className="space-y-1 max-h-36 overflow-y-auto">
              {pdfs.map((pdf) => (
                <div
                  key={pdf.doc_id}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-surface-raised/60 border border-surface-border group"
                >
                  <FileText className="h-3.5 w-3.5 text-primary-400 flex-shrink-0" />
                  <span className="text-xs text-slate-300 flex-1 truncate" title={pdf.filename}>
                    {pdf.filename}
                  </span>
                  <button
                    onClick={() => handleDelete(pdf.doc_id, pdf.filename)}
                    disabled={deletingId === pdf.doc_id}
                    className={cn(
                      'opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-red-500/20 text-red-400',
                      deletingId === pdf.doc_id && 'opacity-100'
                    )}
                    title="Remove"
                  >
                    {deletingId === pdf.doc_id
                      ? <Loader2 className="h-3 w-3 animate-spin" />
                      : <Trash2 className="h-3 w-3" />
                    }
                  </button>
                </div>
              ))}
            </div>
          )}

          {pdfs.length === 0 && !uploading && (
            <p className="text-xs text-slate-600 text-center py-1">
              No PDFs uploaded. Upload one to ask questions about it.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
