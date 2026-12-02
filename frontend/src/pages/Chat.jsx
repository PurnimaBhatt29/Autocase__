import { useState, useRef, useEffect } from 'react';
import { Send, MessageSquare, Bot, User, Sparkles, RotateCcw } from 'lucide-react';
import { sendChatMessage } from '@/services/api';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import VoiceInputButton from '@/components/VoiceInputButton';
import ListenButton from '@/components/ListenButton';
import AnswerModeSelector from '@/components/AnswerModeSelector';

const WELCOME = "Hello! I'm your AI legal assistant, trained on Indian law, constitutional articles, and landmark Supreme Court judgements. Ask me anything.";

const STARTERS = [
  'What are the landmark cases on Article 21?',
  'Explain the basic structure doctrine',
  'What is Section 498A IPC?',
  'How does bail work under CrPC?',
];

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

function Message({ message, idx }) {
  const isUser = message.role === 'user';
  return (
    <div
      className={`flex gap-3 animate-fade-in ${isUser ? 'justify-end' : 'justify-start'}`}
      style={{ animationDelay: `${idx * 0.05}s` }}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-xl bg-primary-600/20 border border-primary-500/20 flex items-center justify-center flex-shrink-0 mt-1">
          <Bot className="h-4 w-4 text-primary-400" />
        </div>
      )}

      <div className={`max-w-[85%] ${isUser ? 'order-first' : ''}`}>
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
            isUser
              ? 'bg-primary-600 text-white rounded-tr-sm shadow-glow-sm'
              : 'bg-surface-raised border border-surface-border text-slate-300 rounded-tl-sm'
          }`}
        >
          {isUser
            ? <span className="whitespace-pre-wrap">{message.content}</span>
            : <MarkdownRenderer content={message.content} />
          }
        </div>
        {!isUser && (
          <ListenButton
            content={message.content}
            className="mt-2"
          />
        )}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-xl bg-surface-raised border border-surface-border flex items-center justify-center flex-shrink-0 mt-1">
          <User className="h-4 w-4 text-slate-400" />
        </div>
      )}
    </div>
  );
}

export default function Chat() {
  const [messages, setMessages] = useState([{ role: 'assistant', content: WELCOME }]);
  const [input, setInput]       = useState('');
  const [inputLanguageCode, setInputLanguageCode] = useState(null);
  const [answerMode, setAnswerMode] = useState('student');
  const [loading, setLoading]   = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef       = useRef(null);

  const scrollToBottom = () => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (text = input, languageCode = inputLanguageCode) => {
    if (!text.trim() || loading) return;
    const userMessage = { role: 'user', content: text };
    setMessages(p => [...p, userMessage]);
    setInput('');
    setInputLanguageCode(null);
    setLoading(true);
    inputRef.current?.focus();

    try {
      const history = messages.map(m => ({ role: m.role, content: m.content }));
      const data = await sendChatMessage(text, history, languageCode, answerMode);
      setMessages(p => [...p, { role: 'assistant', content: data.answer }]);
    } catch {
      setMessages(p => [...p, { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' }]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => { e.preventDefault(); handleSend(); };

  const handleReset = () => {
    setMessages([{ role: 'assistant', content: WELCOME }]);
    setInput('');
    setInputLanguageCode(null);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="h-[calc(100vh-64px)] bg-surface flex flex-col">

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
            </div>
          </div>
        </div>
        <Button variant="ghost" size="sm" onClick={handleReset} className="gap-1.5 text-slate-500 hover:text-slate-300">
          <RotateCcw className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">New chat</span>
        </Button>
      </div>
      <div className="border-b border-surface-border px-4 sm:px-6 py-2.5 glass">
        <div className="max-w-3xl mx-auto">
          <AnswerModeSelector value={answerMode} onChange={setAnswerMode} disabled={loading} />
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6">
        <div className="max-w-3xl mx-auto space-y-5">

          {/* Starter chips — only show when only the welcome message exists */}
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
                    onClick={() => handleSend(s, null)}
                    className="text-xs px-3 py-2 rounded-xl bg-surface-raised border border-surface-border text-slate-400 hover:text-fuchsia-300 hover:border-fuchsia-500/40 transition-all duration-200 text-left"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, idx) => (
            <Message key={idx} message={message} idx={idx} />
          ))}

          {loading && <TypingIndicator />}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input bar */}
      <div className="border-t border-surface-border px-4 sm:px-6 py-4 glass">
        <div className="max-w-3xl mx-auto">
          <form onSubmit={handleSubmit} className="flex gap-2.5">
            <Input
              ref={inputRef}
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                setInputLanguageCode(null);
              }}
              onKeyDown={handleKeyDown}
              placeholder="Ask a legal question... (Enter to send)"
              disabled={loading}
              className="flex-1"
            />
            <VoiceInputButton
              disabled={loading}
              onTranscription={(transcript, detectedCode) => {
                setInput(transcript);
                setInputLanguageCode(detectedCode);
                inputRef.current?.focus();
              }}
            />
            <Button
              type="submit"
              disabled={loading || !input.trim()}
              size="icon"
              className="flex-shrink-0 w-11 h-11 rounded-xl"
            >
              <Send className="h-4 w-4" />
            </Button>
          </form>
          <p className="text-center text-xs text-slate-600 mt-2">
            AI responses are for research purposes only. Not legal advice.
          </p>
        </div>
      </div>
    </div>
  );
}
