import { useEffect, useRef, useState } from 'react';
import {
  FileSearch, UploadCloud, FileText, Loader2, Sparkles, Send,
  ShieldCheck, Trash2, AlertCircle, Database, X,
} from 'lucide-react';
import {
  analyzeLegalDocument, askLegalDocument, deleteLegalDocument,
  listLegalDocuments, uploadLegalDocument,
} from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import ListenButton from '@/components/ListenButton';
import SaveToWorkspaceButton from '@/components/SaveToWorkspaceButton';

const ACCEPTED_EXTENSIONS = ['pdf', 'docx', 'txt'];

function formatSize(bytes) {
  if (!bytes) return '0 KB';
  return bytes < 1024 * 1024
    ? `${Math.max(1, Math.round(bytes / 1024))} KB`
    : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function requestError(error, fallback) {
  return error?.response?.data?.detail || error?.message || fallback;
}

export default function Documents() {
  const fileInputRef = useRef(null);
  const [documents, setDocuments] = useState([]);
  const [selectedDocument, setSelectedDocument] = useState(null);
  const [result, setResult] = useState(null);
  const [question, setQuestion] = useState('');
  const [uploading, setUploading] = useState(false);
  const [analysing, setAnalysing] = useState(false);
  const [asking, setAsking] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadDocuments = async () => {
      try {
        const savedDocuments = await listLegalDocuments();
        setDocuments(savedDocuments);
        if (savedDocuments.length) setSelectedDocument(savedDocuments[savedDocuments.length - 1]);
      } catch (loadError) {
        console.error('Could not load uploaded documents:', loadError);
      }
    };
    loadDocuments();
  }, []);

  const uploadFile = async (file) => {
    if (!file) return;
    const extension = file.name.split('.').pop()?.toLowerCase();
    if (!ACCEPTED_EXTENSIONS.includes(extension)) {
      setError('Upload a PDF, DOCX, or TXT file.');
      return;
    }
    setUploading(true);
    setError('');
    setResult(null);
    try {
      const document = await uploadLegalDocument(file);
      setDocuments((current) => [...current, document]);
      setSelectedDocument(document);
    } catch (uploadError) {
      setError(requestError(uploadError, 'Document upload failed. Please try again.'));
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    uploadFile(event.dataTransfer.files?.[0]);
  };

  const generateBrief = async () => {
    if (!selectedDocument) return;
    setAnalysing(true);
    setError('');
    try {
      setResult(await analyzeLegalDocument(selectedDocument.document_id));
    } catch (analysisError) {
      setError(requestError(analysisError, 'Document analysis failed. Please try again.'));
    } finally {
      setAnalysing(false);
    }
  };

  const askQuestion = async (event) => {
    event.preventDefault();
    if (!selectedDocument || !question.trim()) return;
    setAsking(true);
    setError('');
    try {
      setResult(await askLegalDocument(selectedDocument.document_id, question));
    } catch (questionError) {
      setError(requestError(questionError, 'Could not answer from this document.'));
    } finally {
      setAsking(false);
    }
  };

  const removeDocument = async (documentId) => {
    try {
      await deleteLegalDocument(documentId);
      setDocuments((current) => current.filter((item) => item.document_id !== documentId));
      if (selectedDocument?.document_id === documentId) {
        setSelectedDocument(null);
        setResult(null);
        setQuestion('');
      }
    } catch (deleteError) {
      setError(requestError(deleteError, 'Could not delete this document.'));
    }
  };

  const busy = uploading || analysing || asking;

  return (
    <div className="min-h-screen bg-surface py-10 px-4">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-10 animate-slide-up">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 mb-4 shadow-[0_0_20px_rgba(16,185,129,0.28)]">
            <FileSearch className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Document Analysis</h1>
          <p className="text-slate-400 mt-2 text-sm">Analyze your private legal documents with page-aware source citations</p>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 space-y-4">
            <Card className="p-5">
              <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <UploadCloud className="h-4 w-4 text-emerald-400" />
                Upload a document
              </h2>
              <p className="text-xs text-slate-500 mt-1.5">PDF, DOCX, or TXT · up to 10 MB · text-based PDFs only</p>
              <div
                role="button"
                tabIndex={0}
                onClick={() => fileInputRef.current?.click()}
                onKeyDown={(event) => event.key === 'Enter' && fileInputRef.current?.click()}
                onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
                className={`mt-4 rounded-xl border border-dashed p-6 text-center cursor-pointer transition-colors ${
                  dragging ? 'border-emerald-400 bg-emerald-500/10' : 'border-surface-border bg-surface-raised/50 hover:border-emerald-500/50'
                }`}
              >
                {uploading ? <Loader2 className="h-6 w-6 text-emerald-400 animate-spin mx-auto" /> : <UploadCloud className="h-6 w-6 text-slate-500 mx-auto" />}
                <p className="text-sm text-slate-300 mt-3">{uploading ? 'Extracting document text…' : 'Drop a file here or browse'}</p>
                <p className="text-xs text-slate-500 mt-1">Files are kept in your private workspace</p>
                <input
                  ref={fileInputRef}
                  type="file"
                  className="hidden"
                  accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
                  onChange={(event) => uploadFile(event.target.files?.[0])}
                />
              </div>
            </Card>

            {documents.length > 0 && (
              <Card className="p-4">
                <h2 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
                  <Database className="h-4 w-4 text-slate-500" />
                  Your workspace
                </h2>
                <div className="space-y-2">
                  {documents.map((document) => (
                    <div
                      key={document.document_id}
                      className={`group flex items-start gap-2.5 p-3 rounded-xl border transition-colors ${
                        selectedDocument?.document_id === document.document_id
                          ? 'border-emerald-500/50 bg-emerald-500/5'
                          : 'border-surface-border bg-surface-raised/50 hover:border-slate-500/50'
                      }`}
                    >
                      <button type="button" onClick={() => { setSelectedDocument(document); setResult(null); }} className="flex-1 min-w-0 text-left">
                        <p className="text-sm text-slate-200 font-medium truncate">{document.filename}</p>
                        <p className="text-xs text-slate-500 mt-1">{formatSize(document.size_bytes)} · {document.location_count} source locations</p>
                      </button>
                      <button type="button" onClick={() => removeDocument(document.document_id)} aria-label={`Delete ${document.filename}`} className="p-1.5 rounded-lg text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-colors">
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </Card>
            )}
          </div>

          <div className="lg:col-span-2 space-y-6">
            {error && (
              <Card className="border-red-500/20 bg-red-500/5 p-4">
                <div className="flex gap-2 text-red-400 text-sm"><AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />{error}</div>
              </Card>
            )}

            {selectedDocument ? (
              <>
                <Card className="p-6">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div className="flex items-start gap-3 min-w-0">
                      <div className="w-10 h-10 rounded-xl bg-emerald-500/10 flex items-center justify-center flex-shrink-0"><FileText className="h-5 w-5 text-emerald-400" /></div>
                      <div className="min-w-0">
                        <h2 className="text-base font-semibold text-slate-100 truncate">{selectedDocument.filename}</h2>
                        <p className="text-xs text-slate-500 mt-1">Private source · {selectedDocument.location_count} page/paragraph locations · answers cite only this file</p>
                      </div>
                    </div>
                    <Button onClick={generateBrief} disabled={busy} size="sm" className="bg-emerald-600 hover:bg-emerald-500 flex-shrink-0">
                      {analysing ? <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Analysing…</> : <><Sparkles className="h-3.5 w-3.5" /> Create brief</>}
                    </Button>
                  </div>
                  <form onSubmit={askQuestion} className="flex gap-2 mt-5 pt-5 border-t border-surface-border">
                    <Input value={question} onChange={(event) => setQuestion(event.target.value)} disabled={busy} placeholder="Ask only about this document, e.g. What is the final order?" className="flex-1" />
                    <Button type="submit" disabled={busy || !question.trim()} size="icon" className="w-11 h-11 flex-shrink-0 bg-emerald-600 hover:bg-emerald-500"><Send className="h-4 w-4" /></Button>
                  </form>
                </Card>

                {(analysing || asking) && (
                  <Card className="p-6 animate-fade-in"><div className="flex items-center gap-3 text-slate-400 text-sm"><Loader2 className="h-5 w-5 text-emerald-400 animate-spin" />Generating a source-cited answer from your document…</div></Card>
                )}

                {result && !analysing && !asking && (
                  <Card className="animate-slide-up">
                    <div className="p-6 pb-0 flex items-center justify-between gap-4">
                      <div><h2 className="text-lg font-semibold text-slate-100">Document result</h2><p className="text-xs text-slate-500 mt-0.5">Every supported claim is cited to the uploaded file.</p></div>
                      <div className="flex items-center gap-2">
                        <ListenButton content={result.answer} />
                        <SaveToWorkspaceButton
                          title={`${selectedDocument.filename} document research`}
                          content={result.answer}
                          itemType="document_analysis"
                          sources={result.sources || []}
                        />
                      </div>
                    </div>
                    <div className="p-6"><MarkdownRenderer content={result.answer} /></div>
                    {result.sources?.length > 0 && (
                      <div className="px-6 pb-6"><div className="border-t border-surface-border pt-5"><h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2"><ShieldCheck className="h-4 w-4 text-emerald-400" />Document passages used ({result.sources.length})</h3><div className="space-y-2">{result.sources.map((source) => (<div key={source.location} className="p-3 rounded-xl bg-surface-raised/60 border border-surface-border"><p className="text-xs font-semibold text-emerald-400">[{source.location}]</p><p className="text-xs text-slate-400 mt-1 leading-relaxed">{source.excerpt}</p></div>))}</div></div></div>
                    )}
                  </Card>
                )}
              </>
            ) : (
              <Card className="flex flex-col items-center justify-center min-h-80 text-center p-8"><div className="w-16 h-16 rounded-2xl bg-surface-raised flex items-center justify-center mb-4"><FileSearch className="h-7 w-7 text-slate-600" /></div><p className="text-slate-300 font-medium">Upload a legal document to begin</p><p className="text-slate-600 text-sm mt-1 max-w-sm">Create a cited brief or ask questions about a private PDF, DOCX, or TXT file.</p></Card>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
