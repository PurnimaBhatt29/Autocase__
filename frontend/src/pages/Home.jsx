import { Link } from 'react-router-dom';
import { Search, Scale, MessageSquare, FileText, GitCompare, Zap, ArrowRight, Database, Globe, BrainCircuit } from 'lucide-react';
import Card from '@/components/Card';
import Button from '@/components/Button';

const FEATURES = [
  {
    icon: Search,
    color: 'from-blue-500 to-indigo-600',
    glow: 'group-hover:shadow-[0_0_24px_rgba(99,102,241,0.35)]',
    title: 'Legal Search',
    description: 'Search thousands of judgements, cases, and legal documents with AI-powered relevance.',
    link: '/search',
    badge: 'Most used',
  },
  {
    icon: GitCompare,
    color: 'from-violet-500 to-purple-600',
    glow: 'group-hover:shadow-[0_0_24px_rgba(139,92,246,0.35)]',
    title: 'Compare Cases',
    description: 'Side-by-side comparison of two legal cases with in-depth AI analysis.',
    link: '/compare',
  },
  {
    icon: Scale,
    color: 'from-cyan-500 to-teal-600',
    glow: 'group-hover:shadow-[0_0_24px_rgba(20,184,166,0.35)]',
    title: 'Legal Acts',
    description: 'Browse constitutional articles, IPC sections, and CrPC provisions instantly.',
    link: '/acts',
  },
  {
    icon: MessageSquare,
    color: 'from-fuchsia-500 to-pink-600',
    glow: 'group-hover:shadow-[0_0_24px_rgba(217,70,239,0.35)]',
    title: 'AI Chat',
    description: 'Converse with an AI legal assistant trained on Indian law and landmark cases.',
    link: '/chat',
  },
];

const RAG_PILLARS = [
  { icon: Database, title: 'ChromaDB Vector Store', desc: 'Semantic search over ingested legal docs' },
  { icon: Globe,    title: 'Live Web Retrieval',    desc: 'Fetches from Indian Kanoon & BareActs' },
  { icon: BrainCircuit, title: 'LLM Synthesis',    desc: 'Groq LLaMA 70B + Gemini fallback' },
];

export default function Home() {
  return (
    <div className="min-h-screen bg-surface">
      {/* Hero */}
      <section className="relative overflow-hidden pt-20 pb-24 px-4">
        {/* Background decoration */}
        <div className="absolute inset-0 mesh-gradient pointer-events-none" />
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[500px] bg-primary-600/8 rounded-full blur-3xl pointer-events-none" />

        <div className="relative max-w-4xl mx-auto text-center animate-slide-up">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-primary-500/10 border border-primary-500/20 text-primary-300 text-xs font-semibold uppercase tracking-widest mb-6">
            <Zap className="h-3.5 w-3.5 text-yellow-400" />
            Powered by Dynamic RAG
          </div>

          <h1 className="text-5xl sm:text-6xl font-extrabold text-white mb-6 leading-tight tracking-tight">
            AI-Powered{' '}
            <span className="gradient-text">Legal Research</span>
            <br />for Indian Law
          </h1>

          <p className="text-lg text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
            Search cases, compare judgements, explore constitutional articles, and chat with an AI
            legal assistant — all in one platform.
          </p>

          <div className="flex flex-wrap justify-center gap-3">
            <Link to="/search">
              <Button size="lg" className="gap-2 shadow-glow">
                <Search className="h-4 w-4" />
                Start Researching
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/chat">
              <Button variant="secondary" size="lg" className="gap-2">
                <MessageSquare className="h-4 w-4" />
                Ask a Question
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Feature cards */}
      <section className="max-w-7xl mx-auto px-4 pb-20">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {FEATURES.map(({ icon: Icon, color, glow, title, description, link, badge }) => (
            <Link key={link} to={link} className="group">
              <Card
                hover
                className={`h-full p-6 transition-all duration-300 ${glow}`}
              >
                <div className={`w-12 h-12 rounded-2xl bg-gradient-to-br ${color} flex items-center justify-center mb-4 shadow-lg group-hover:scale-110 transition-transform duration-300`}>
                  <Icon className="h-6 w-6 text-white" />
                </div>
                <div className="flex items-center gap-2 mb-2">
                  <h3 className="text-base font-semibold text-slate-100">{title}</h3>
                  {badge && (
                    <span className="text-[10px] px-2 py-0.5 bg-primary-500/15 text-primary-300 rounded-full border border-primary-500/20 font-medium">
                      {badge}
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-400 leading-relaxed">{description}</p>
                <div className="mt-4 flex items-center gap-1 text-xs text-primary-400 font-medium opacity-0 group-hover:opacity-100 translate-y-1 group-hover:translate-y-0 transition-all duration-200">
                  Open <ArrowRight className="h-3 w-3" />
                </div>
              </Card>
            </Link>
          ))}
        </div>
      </section>

      {/* Dynamic RAG section */}
      <section className="max-w-7xl mx-auto px-4 pb-16">
        <Card glow className="overflow-hidden">
          <div className="relative p-8 sm:p-12">
            {/* Decorative */}
            <div className="absolute top-0 right-0 w-64 h-64 bg-primary-600/10 rounded-full blur-3xl pointer-events-none" />

            <div className="relative max-w-3xl">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-yellow-400/10 border border-yellow-400/20 text-yellow-300 text-xs font-semibold mb-5">
                <Zap className="h-3.5 w-3.5" />
                Dynamic RAG Technology
              </div>

              <h2 className="text-3xl font-bold text-white mb-3">
                Self-learning knowledge base
              </h2>
              <p className="text-slate-400 mb-8 leading-relaxed">
                When your query isn't in the local database, AutoCase automatically fetches live
                documents from Indian Kanoon and BareActs, then stores them permanently — so the
                system gets smarter with every search.
              </p>

              <div className="grid sm:grid-cols-3 gap-4">
                {RAG_PILLARS.map(({ icon: Icon, title, desc }) => (
                  <div key={title} className="flex gap-3 items-start p-4 rounded-xl bg-surface-raised/60 border border-surface-border">
                    <div className="w-8 h-8 rounded-lg bg-primary-600/20 flex items-center justify-center flex-shrink-0">
                      <Icon className="h-4 w-4 text-primary-400" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-slate-200">{title}</p>
                      <p className="text-xs text-slate-500 mt-0.5">{desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* Case Brief CTA */}
      <section className="max-w-7xl mx-auto px-4 pb-20">
        <div className="relative rounded-2xl overflow-hidden bg-gradient-to-br from-violet-600/20 to-fuchsia-600/20 border border-violet-500/20 p-8 sm:p-12 text-center">
          <div className="absolute inset-0 bg-gradient-to-br from-violet-600/5 to-fuchsia-600/5 pointer-events-none" />
          <FileText className="h-12 w-12 mx-auto mb-4 text-violet-400" />
          <h2 className="text-2xl font-bold text-white mb-2">Generate structured case briefs</h2>
          <p className="text-slate-400 mb-6 max-w-xl mx-auto text-sm">
            Get facts, issues, arguments, judgement, and legal reasoning in a clean structured format — ready to export as DOCX.
          </p>
          <Link to="/search">
            <Button size="lg" className="bg-violet-600 hover:bg-violet-500 shadow-[0_0_20px_rgba(139,92,246,0.3)]">
              <FileText className="h-4 w-4" />
              Generate Case Brief
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}
