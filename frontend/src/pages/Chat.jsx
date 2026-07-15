/**
 * Chat.jsx — Enhanced with:
 *   Feature 1: PDF Upload Panel
 *   Feature 2: Chat History sidebar
 *   Feature 3: Voice Input (microphone)
 *   Feature 4: Voice Output (speaker / TTS)
 *
 * All existing chat logic is preserved unchanged.
 */
import { useState, useRef, useEffect } from 'react';
import {
  Send, MessageSquare, Bot, User, Sparkles, RotateCcw,
  Mic, MicOff, Volume2, VolumeX, Pause, Play, Square,
  ChevronDown, AlertCircle,
} from 'lucide-react';
import { sendChatMessage, getMessages, createSession } from '@/services/api';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import PDFUploadPanel from '@/components/PDFUploadPanel';
import ChatHistorySidebar from '@/components/ChatHistorySidebar';
import { useVoiceInput } from '@/hooks/useVoiceInput';
import { useVoiceOutput } from '@/hooks/useVoiceOutput';
import { cn } from '@/utils/cn';
import { supabase } from '@/services/supabase';

const WELCOME = "Hello! I'm your AI legal assistant, trained on Indian law, constitutional articles, and landmark Supreme Court judgements. Ask me anything.";

const STARTERS = [
  'What are the landmark cases on Article 21?',
  'Explain the basic structure doctrine',
  'What is Section 498A IPC?',
  'How does bail work under CrPC?',
];

// ── Typing indicator ──────────────────────────────────────────────────────────
function TypingIndicator() {
  return (
    <div className="flex justify-start animate-fade-in">
      <div className="flex items-center gap-3 max-w-[85%]">
        <div className="w-8 h-8 rounded-xl bg-primary-600/20 border border-primary-500/20 flex items-center justify-center flex-shrink-0">
          <Bot className="h-4 w-4 text-primary-400" />
        </div>
        <div className="bg-surface-raised border border-surface-border rounded-2xl rounded-tl-sm px-4 py-3">
          <div className="flex items-center gap-1.5">
            <div className="typing-dot" />
            <div className="typing-dot" />
            <div className="typing-dot" />
          </div>
        </div>
      </div>
    </div>
  );
}

// ── TTS controls for each assistant message ───────────────────────────────────
function TTSControls({ content, voiceOutput }) {
  const { speak, pause, resume, stop, restart, speaking, paused, rate, setRate, supported } = voiceOutput;
  if (!supported) return null;

  return (
    <div className="flex items-center gap-1 mt-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
      {!speaking ? (
        <button
          onClick={() => speak(content)}
          className="p-1 rounded-lg text-slate-500 hover:text-primary-400 hover:bg-surface-raised transition-colors"
          title="Read aloud"
        >
          <Volume2 className="h-3.5 w-3.5" />
        </button>
      ) : (
        <>
          {paused ? (
            <button onClick={resume} className="p-1 rounded-lg text-primary-400 hover:bg-surface-raised" title="Resume">
              <Play className="h-3.5 w-3.5" />
            </button>
          ) : (
            <button onClick={pause} className="p-1 rounded-lg text-yellow-400 hover:bg-surface-raised" title="Pause">
              <Pause className="h-3.5 w-3.5" />
            </button>
          )}
          <button onClick={stop} className="p-1 rounded-lg text-red-400 hover:bg-surface-raised" title="Stop">
            <Square className="h-3.5 w-3.5" />
          </button>
          <button onClick={() => restart(content)} className="p-1 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-surface-raised" title="Restart">
            <RotateCcw className="h-3 w-3" />
          </button>
        </>
      )}

      {/* Speed selector */}
      <select
        value={rate}
        onChange={e => setRate(Number(e.target.value))}
        className="text-xs bg-transparent text-slate-600 hover:text-slate-400 border-none outline-none cursor-pointer ml-0.5"
        title="Playback speed"
      >
        <option value={0.75}>0.75×</option>
        <option value={1.0}>1×</option>
        <option value={1.25}>1.25×</option>
        <option value={1.5}>1.5×</option>
        <option value={2.0}>2×</option>
      </select>
    </div>
  );
}

// ── Single message bubble ─────────────────────────────────────────────────────
function Message({ message, idx, voiceOutput }) {
  const isUser = message.role === 'user';
  return (
    <div
      className={cn('flex gap-3 animate-fade-in', isUser ? 'justify-end' : 'justify-start')}
      style={{ animationDelay: `${Math.min(idx * 0.05, 0.3)}s` }}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-xl bg-primary-600/20 border border-primary-500/20 flex items-center justify-center flex-shrink-0 mt-1">
          <Bot className="h-4 w-4 text-primary-400" />
        </div>
      )}

      <div className={cn('max-w-[85%] group', isUser && 'order-first')}>
        <div
          className={cn(
            'rounded-2xl px-4 py-3 text-sm leading-relaxed',
            isUser
              ? 'bg-primary-600 text-white rounded-tr-sm shadow-glow-sm'
              : 'bg-surface-raised border border-surface-border text-slate-300 rounded-tl-sm'
          )}
        >
          {isUser
            ? <span className="whitespace-pre-wrap">{message.content}</span>
            : <MarkdownRenderer content={message.content} />
          }
        </div>
        {!isUser && <TTSControls content={message.content} voiceOutput={voiceOutput} />}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-xl bg-surface-raised border border-surface-border flex items-center justify-center flex-shrink-0 mt-1">
          <User className="h-4 w-4 text-slate-400" />
        </div>
      )}
    </div>
  );
}

// ═════════════════════════════════════════════════════════════════════════════
// Main Chat page
// ═════════════════════════════════════════════════════════════════════════════
export default function Chat() {
  const [messages, setMessages]       = useState([{ role: 'assistant', content: WELCOME }]);
  const [input, setInput]             = useState('');
  const [loading, setLoading]         = useState(false);
  const [sessionId, setSessionId]     = useState(null);
  const [activePdfDocId, setActivePdfDocId] = useState(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [userId, setUserId]           = useState(null);
  const [showPdfPanel, setShowPdfPanel] = useState(false);

  const messagesEndRef = useRef(null);
  const inputRef       = useRef(null);

  // Voice hooks
  const voiceOutput = useVoiceOutput();
  const voiceInput  = useVoiceInput({
    onResult: (text) => {
      setInput(prev => (prev ? prev + ' ' + text : text));
    },
  });

  // Get Supabase user id
  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session?.user?.id) setUserId(session.user.id);
    });
  }, []);

  const scrollToBottom = () => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  useEffect(() => scrollToBottom(), [messages, loading]);

  // ── Send message ────────────────────────────────────────────────────────
  const handleSend = async (text = input) => {
    if (!text.trim() || loading) return;

    // Stop any ongoing TTS
    voiceOutput.stop();

    const userMessage = { role: 'user', content: text };
    setMessages(p => [...p, userMessage]);
    setInput('');
    setLoading(true);
    inputRef.current?.focus();

    // Auto-create session on first message if user is logged in
    let currentSessionId = sessionId;
    if (!currentSessionId && userId) {
      try {
        const session = await createSession(userId, text.slice(0, 60));
        if (session?.id) {
          currentSessionId = session.id;
          setSessionId(session.id);
        }
      } catch { /* non-fatal */ }
    }

    try {
      const history = messages.map(m => ({ role: m.role, content: m.content }));
      const data = await sendChatMessage(text, history, currentSessionId, activePdfDocId);
      setMessages(p => [...p, { role: 'assistant', content: data.answer }]);
    } catch {
      setMessages(p => [...p, { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' }]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => { e.preventDefault(); handleSend(); };

  const handleReset = () => {
    voiceOutput.stop();
    setMessages([{ role: 'assistant', content: WELCOME }]);
    setInput('');
    setSessionId(null);
    setActivePdfDocId(null);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Load history session
  const handleSelectSession = async (session) => {
    if (!session?.id) return;
    setSessionId(session.id);
    try {
      const msgs = await getMessages(session.id);
      if (msgs.length > 0) {
        setMessages(msgs.map(m => ({ role: m.role, content: m.content })));
      }
    } catch { /* non-fatal */ }
  };

  // PDF upload success — notify user via chat
  const handlePdfUpload = (result) => {
    setActivePdfDocId(result.doc_id);
    setMessages(p => [
      ...p,
      {
        role: 'assistant',
        content: `✓ **"${result.filename}"** has been uploaded and indexed (${result.chunks_stored} chunks from ${result.pages_extracted} pages).\n\nYou can now ask questions about this document, for example:\n- *Summarize this document*\n- *What are the legal obligations mentioned?*\n- *What clauses mention arbitration?*`,
      },
    ]);
  };

  // Voice input toggle
  const handleVoiceToggle = () => {
    if (voiceInput.listening) voiceInput.stopListening();
    else voiceInput.startListening();
  };

  return (
    <div className="h-[calc(100vh-64px)] bg-surface flex">

      {/* ── History sidebar ───────────────────────────────────────────────── */}
      {userId && (
        <ChatHistorySidebar
          userId={userId}
          activeSessionId={sessionId}
          onSelectSession={handleSelectSession}
          onNewChat={(session) => {
            handleReset();
            if (session?.id) setSessionId(session.id);
          }}
          collapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed(c => !c)}
        />
      )}

      {/* ── Main chat area ────────────────────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0">

        {/* Header */}
        <div className="border-b border-surface-border px-4 sm:px-6 py-4 flex items-center justify-between glass">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-fuchsia-500 to-pink-600 flex items-center justify-center shadow-[0_0_16px_rgba(217,70,239,0.3)]">
              <MessageSquare className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-slate-100">Legal AI Assistant</h1>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
                <span className="text-xs text-slate-500">Online · Indian Law Specialist</span>
                {activePdfDocId && (
                  <span className="ml-1 px-1.5 py-0.5 text-xs bg-primary-500/15 text-primary-300 border border-primary-500/20 rounded-full">
                    PDF active
                  </span>
                )}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowPdfPanel(p => !p)}
              className="gap-1.5 text-slate-500 hover:text-slate-300 text-xs"
              title="Toggle PDF panel"
            >
              PDF
              <ChevronDown className={cn('h-3 w-3 transition-transform', showPdfPanel && 'rotate-180')} />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleReset}
              className="gap-1.5 text-slate-500 hover:text-slate-300"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span className="hidden sm:inline text-xs">New chat</span>
            </Button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6">
          <div className="max-w-3xl mx-auto space-y-5">

            {/* Starter chips */}
            {messages.length === 1 && (
              <div className="animate-slide-up">
                <div className="flex items-center gap-2 mb-3">
                  <Sparkles className="h-3.5 w-3.5 text-slate-500" />
                  <p className="text-xs text-slate-500 font-medium uppercase tracking-wide">Try asking</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {STARTERS.map((s) => (
                    <button
                      key={s}
                      onClick={() => handleSend(s)}
                      className="text-xs px-3 py-2 rounded-xl bg-surface-raised border border-surface-border text-slate-400 hover:text-fuchsia-300 hover:border-fuchsia-500/40 transition-all duration-200 text-left"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((message, idx) => (
              <Message key={idx} message={message} idx={idx} voiceOutput={voiceOutput} />
            ))}

            {loading && <TypingIndicator />}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Bottom area: PDF panel + input bar */}
        <div className="border-t border-surface-border glass">
          <div className="max-w-3xl mx-auto px-4 sm:px-6">

            {/* PDF Upload Panel (collapsible) */}
            {showPdfPanel && (
              <div className="pt-3 animate-slide-up">
                <PDFUploadPanel onUploadSuccess={handlePdfUpload} />
              </div>
            )}

            {/* Voice input error */}
            {voiceInput.error && (
              <div className="flex items-center gap-2 text-xs text-red-400 mt-2 px-1">
                <AlertCircle className="h-3.5 w-3.5 flex-shrink-0" />
                {voiceInput.error}
              </div>
            )}

            {/* Live transcript preview */}
            {voiceInput.listening && voiceInput.transcript && (
              <p className="text-xs text-primary-300 mt-2 px-1 italic animate-pulse">
                🎤 {voiceInput.transcript}
              </p>
            )}

            {/* Input row */}
            <form onSubmit={handleSubmit} className="flex gap-2 py-4">
              <Input
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={voiceInput.listening ? 'Listening...' : 'Ask a legal question... (Enter to send)'}
                disabled={loading}
                className="flex-1"
              />

              {/* Voice input button — Feature 3 */}
              {voiceInput.supported && (
                <button
                  type="button"
                  onClick={handleVoiceToggle}
                  title={voiceInput.listening ? 'Stop recording' : 'Voice input'}
                  className={cn(
                    'flex-shrink-0 w-11 h-11 rounded-xl flex items-center justify-center transition-all duration-200 border',
                    voiceInput.listening
                      ? 'bg-red-500/20 border-red-500/40 text-red-400 animate-pulse'
                      : 'bg-surface-raised border-surface-border text-slate-400 hover:text-primary-400 hover:border-primary-500/40'
                  )}
                >
                  {voiceInput.listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </button>
              )}

              {/* Send button */}
              <Button
                type="submit"
                disabled={loading || !input.trim()}
                size="icon"
                className="flex-shrink-0 w-11 h-11 rounded-xl"
              >
                <Send className="h-4 w-4" />
              </Button>
            </form>

            <p className="text-center text-xs text-slate-600 pb-3">
              AI responses are for research purposes only. Not legal advice.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
