import { useState } from 'react';
import { Scale, Loader2, Search, ChevronDown, ChevronUp, BookOpen, Sparkles, Hash } from 'lucide-react';
import { legalQuery } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import VoiceInputButton from '@/components/VoiceInputButton';
import ListenButton from '@/components/ListenButton';
import SaveToWorkspaceButton from '@/components/SaveToWorkspaceButton';
import AnswerModeSelector from '@/components/AnswerModeSelector';

const ACT_CATEGORIES = [
  {
    category: 'Fundamental Rights (Part III)',
    color: 'text-blue-400',
    dot: 'bg-blue-500',
    acts: [
      { id: 1,  name: 'Article 12 – Definition of State',                   query: 'Article 12 definition of State in Indian Constitution' },
      { id: 2,  name: 'Article 13 – Laws inconsistent with FR',             query: 'Article 13 laws inconsistent with fundamental rights void' },
      { id: 3,  name: 'Article 14 – Equality before law',                   query: 'Article 14 equality before law right to equality' },
      { id: 4,  name: 'Article 15 – Prohibition of discrimination',         query: 'Article 15 prohibition of discrimination on grounds of religion race caste sex' },
      { id: 5,  name: 'Article 16 – Equality in public employment',         query: 'Article 16 equality of opportunity in public employment' },
      { id: 6,  name: 'Article 17 – Abolition of untouchability',           query: 'Article 17 abolition of untouchability' },
      { id: 7,  name: 'Article 19 – Freedom of speech & expression',        query: 'Article 19 freedom of speech expression assembly movement' },
      { id: 8,  name: 'Article 20 – Protection against conviction',         query: 'Article 20 protection in respect of conviction for offences' },
      { id: 9,  name: 'Article 21 – Right to life and liberty',             query: 'Article 21 right to life and personal liberty' },
      { id: 10, name: 'Article 21A – Right to education',                   query: 'Article 21A right to education free compulsory education children' },
      { id: 11, name: 'Article 22 – Protection against arrest',             query: 'Article 22 protection against arrest and detention' },
      { id: 12, name: 'Article 25 – Freedom of religion',                   query: 'Article 25 freedom of conscience and religion' },
      { id: 13, name: 'Article 32 – Constitutional remedies',               query: 'Article 32 right to constitutional remedies writ jurisdiction Supreme Court' },
    ],
  },
  {
    category: 'Directive Principles (Part IV)',
    color: 'text-cyan-400',
    dot: 'bg-cyan-500',
    acts: [
      { id: 14, name: 'Article 38 – State to secure social order',          query: 'Article 38 state to secure social order for welfare of people' },
      { id: 15, name: 'Article 39 – Certain policy principles',             query: 'Article 39 directive principles equal pay equal work' },
      { id: 16, name: 'Article 44 – Uniform civil code',                    query: 'Article 44 uniform civil code in India' },
      { id: 17, name: 'Article 48A – Protection of environment',            query: 'Article 48A protection and improvement of environment forests and wildlife' },
    ],
  },
  {
    category: 'Supreme Court & High Court Powers',
    color: 'text-violet-400',
    dot: 'bg-violet-500',
    acts: [
      { id: 18, name: 'Article 32 – SC writ jurisdiction',                  query: 'Article 32 Supreme Court writ jurisdiction enforcement fundamental rights' },
      { id: 19, name: 'Article 136 – Special leave to appeal (SLP)',        query: 'Article 136 special leave petition SLP Supreme Court' },
      { id: 20, name: 'Article 141 – Law declared by Supreme Court',        query: 'Article 141 law declared by Supreme Court binding on all courts' },
      { id: 21, name: 'Article 226 – HC writ jurisdiction',                 query: 'Article 226 High Court writ jurisdiction certiorari mandamus habeas corpus' },
      { id: 22, name: 'Article 227 – Superintendence by HC',                query: 'Article 227 superintendence of High Court over subordinate courts' },
    ],
  },
  {
    category: 'Criminal Law – IPC Sections',
    color: 'text-rose-400',
    dot: 'bg-rose-500',
    acts: [
      { id: 23, name: 'Section 302 – Murder',                               query: 'Section 302 IPC punishment for murder' },
      { id: 24, name: 'Section 307 – Attempt to murder',                    query: 'Section 307 IPC attempt to commit murder' },
      { id: 25, name: 'Section 376 – Rape',                                 query: 'Section 376 IPC punishment for rape' },
      { id: 26, name: 'Section 420 – Cheating',                             query: 'Section 420 IPC cheating dishonestly inducing delivery of property' },
      { id: 27, name: 'Section 498A – Cruelty to wife',                     query: 'Section 498A IPC husband or relative subjecting wife to cruelty' },
    ],
  },
  {
    category: 'Code of Criminal Procedure (CrPC)',
    color: 'text-amber-400',
    dot: 'bg-amber-500',
    acts: [
      { id: 28, name: 'Section 154 – FIR',                                  query: 'Section 154 CrPC first information report FIR' },
      { id: 29, name: 'Section 161 – Statement of witnesses',               query: 'Section 161 CrPC examination of witnesses by police' },
      { id: 30, name: 'Section 437 – Bail',                                 query: 'Section 437 CrPC bail bailable non-bailable offences' },
      { id: 31, name: 'Section 482 – HC inherent powers',                   query: 'Section 482 CrPC inherent powers of High Court to quash FIR' },
    ],
  },
];

export default function Acts() {
  const [selectedAct, setSelectedAct]   = useState(null);
  const [result, setResult]             = useState(null);
  const [loading, setLoading]           = useState(false);
  const [customQuery, setCustomQuery]   = useState('');
  const [customLanguageCode, setCustomLanguageCode] = useState(null);
  const [answerMode, setAnswerMode] = useState('student');
  const [expandedCategories, setExpandedCategories] = useState({ 0: true });

  const fetchAct = async (act, languageCode = null, selectedAnswerMode = answerMode) => {
    setSelectedAct(act);
    setAnswerMode(selectedAnswerMode);
    setLoading(true);
    setResult(null);
    try {
      const data = await legalQuery(act.query, languageCode, null, selectedAnswerMode);
      setResult(data);
    } catch {
      setResult({ answer: 'Error fetching data. Please try again.' });
    } finally {
      setLoading(false);
    }
  };

  const handleCustomSearch = async (e) => {
    e.preventDefault();
    if (!customQuery.trim()) return;
    fetchAct(
      { id: 'custom', name: customQuery, query: customQuery },
      customLanguageCode,
    );
  };

  const toggleCategory = (idx) =>
    setExpandedCategories(p => ({ ...p, [idx]: !p[idx] }));

  return (
    <div className="min-h-screen bg-surface py-10 px-4">
      <div className="max-w-6xl mx-auto">

        {/* Header */}
        <div className="text-center mb-10 animate-slide-up">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500 to-teal-600 mb-4 shadow-[0_0_20px_rgba(20,184,166,0.3)]">
            <BookOpen className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Constitutional Articles &amp; Legal Acts</h1>
          <p className="text-slate-400 mt-2 text-sm">Browse common provisions or type any custom legal query</p>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">

          {/* LEFT PANEL */}
          <div className="lg:col-span-1 space-y-4">

            {/* Custom search */}
            <Card glow className="p-5">
              <h2 className="text-sm font-semibold text-slate-200 mb-1 flex items-center gap-2">
                <Search className="h-4 w-4 text-primary-400" />
                Custom Query
              </h2>
              <p className="text-xs text-slate-500 mb-3">Search any article, section, or legal topic</p>
              <form onSubmit={handleCustomSearch} className="space-y-2.5">
                <div className="flex gap-2">
                  <Input
                    placeholder="e.g. Section 420 IPC cheating..."
                    value={customQuery}
                    onChange={(e) => {
                      setCustomQuery(e.target.value);
                      setCustomLanguageCode(null);
                    }}
                    icon={<Hash className="h-3.5 w-3.5" />}
                  />
                  <VoiceInputButton
                    onTranscription={(transcript, detectedCode) => {
                      setCustomQuery(transcript);
                      setCustomLanguageCode(detectedCode);
                    }}
                  />
                </div>
                <Button type="submit" className="w-full" size="sm">
                  <Search className="h-3.5 w-3.5" /> Search
                </Button>
              </form>
              <AnswerModeSelector
                value={answerMode}
                disabled={loading}
                className="mt-4"
                onChange={(mode) => {
                  if (selectedAct) {
                    fetchAct(selectedAct, customLanguageCode, mode);
                  } else {
                    setAnswerMode(mode);
                  }
                }}
              />
            </Card>

            {/* Category accordion */}
            <Card className="p-4">
              <h2 className="text-sm font-semibold text-slate-300 mb-3 px-1">Quick Access</h2>
              <div className="space-y-1.5">
                {ACT_CATEGORIES.map((cat, idx) => (
                  <div key={idx} className="rounded-xl overflow-hidden border border-surface-border">
                    <button
                      onClick={() => toggleCategory(idx)}
                      className="w-full flex items-center justify-between px-3 py-2.5 bg-surface-raised hover:bg-surface-muted text-sm font-medium text-slate-300 transition-colors"
                    >
                      <div className="flex items-center gap-2">
                        <span className={`w-2 h-2 rounded-full ${cat.dot}`} />
                        <span className={`text-xs font-semibold ${cat.color}`}>{cat.category}</span>
                      </div>
                      {expandedCategories[idx]
                        ? <ChevronUp className="h-3.5 w-3.5 text-slate-500" />
                        : <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                      }
                    </button>

                    {expandedCategories[idx] && (
                      <div className="bg-surface divide-y divide-surface-border/50">
                        {cat.acts.map((act) => (
                          <button
                            key={act.id}
                            onClick={() => fetchAct(act)}
                            className={`w-full text-left px-3 py-2 text-xs transition-all flex items-center gap-2 ${
                              selectedAct?.id === act.id
                                ? 'bg-primary-600/15 text-primary-300'
                                : 'text-slate-400 hover:bg-surface-raised hover:text-slate-200'
                            }`}
                          >
                            <Scale className="h-3 w-3 flex-shrink-0 opacity-50" />
                            <span className="truncate">{act.name}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* RIGHT PANEL */}
          <div className="lg:col-span-2">
            {loading ? (
              <Card className="p-6 animate-fade-in">
                <div className="flex items-center gap-3 mb-6">
                  <Sparkles className="h-5 w-5 text-cyan-400 animate-pulse" />
                  <p className="text-slate-400 text-sm">Fetching legal information...</p>
                </div>
                <div className="space-y-3">
                  {[75, 60, 85, 50, 70, 65].map((w, i) => (
                    <div key={i} className="h-3 rounded-full skeleton" style={{ width: `${w}%` }} />
                  ))}
                </div>
              </Card>
            ) : result ? (
              <Card className="animate-slide-up">
                <div className="p-6 pb-0 border-b border-surface-border mb-0">
                  <div className="flex items-start gap-3 justify-between">
                    <div className="w-8 h-8 rounded-lg bg-cyan-500/10 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <Scale className="h-4 w-4 text-cyan-400" />
                    </div>
                    <div>
                      <h2 className="text-base font-semibold text-slate-100 leading-tight">
                        {selectedAct?.name}
                      </h2>
                      <p className="text-xs text-slate-500 mt-0.5">AI-generated legal summary</p>
                      {result.metadata?.language?.name && (
                        <p className="text-xs text-emerald-400/80 mt-1">
                          Detected language: {result.metadata.language.name}
                        </p>
                      )}
                    </div>
                    <ListenButton
                      content={result.answer}
                      languageCode={result.metadata?.language?.code || customLanguageCode || 'en'}
                      className="flex-shrink-0"
                    />
                    <SaveToWorkspaceButton
                      title={selectedAct?.name || 'Legal provision research'}
                      content={result.answer}
                      itemType="legal_provision"
                      sources={result.sources || []}
                      className="flex-shrink-0"
                    />
                  </div>
                </div>
                <div className="p-6">
                  <MarkdownRenderer content={result.answer} />
                </div>
              </Card>
            ) : (
              <Card className="flex flex-col items-center justify-center h-72 text-center p-8">
                <div className="w-16 h-16 rounded-2xl bg-surface-raised flex items-center justify-center mb-4">
                  <Scale className="h-7 w-7 text-slate-600" />
                </div>
                <p className="text-slate-400 font-medium">No article selected</p>
                <p className="text-slate-600 text-sm mt-1">
                  Pick an article from the left panel or type a custom query
                </p>
              </Card>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
