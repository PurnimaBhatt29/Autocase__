import { useState } from 'react';
import { Scale, Loader2, Search, Plus, ChevronDown, ChevronUp } from 'lucide-react';
import { legalQuery } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';

const ACT_CATEGORIES = [
  {
    category: 'Fundamental Rights (Part III)',
    acts: [
      { id: 1, name: 'Article 12 – Definition of State', query: 'Article 12 definition of State in Indian Constitution' },
      { id: 2, name: 'Article 13 – Laws inconsistent with Fundamental Rights', query: 'Article 13 laws inconsistent with fundamental rights void' },
      { id: 3, name: 'Article 14 – Equality before law', query: 'Article 14 equality before law right to equality' },
      { id: 4, name: 'Article 15 – Prohibition of discrimination', query: 'Article 15 prohibition of discrimination on grounds of religion race caste sex' },
      { id: 5, name: 'Article 16 – Equality in public employment', query: 'Article 16 equality of opportunity in public employment' },
      { id: 6, name: 'Article 17 – Abolition of untouchability', query: 'Article 17 abolition of untouchability' },
      { id: 7, name: 'Article 19 – Freedom of speech & expression', query: 'Article 19 freedom of speech expression assembly movement' },
      { id: 8, name: 'Article 20 – Protection in respect of conviction', query: 'Article 20 protection in respect of conviction for offences' },
      { id: 9, name: 'Article 21 – Right to life and personal liberty', query: 'Article 21 right to life and personal liberty' },
      { id: 10, name: 'Article 21A – Right to education', query: 'Article 21A right to education free compulsory education children' },
      { id: 11, name: 'Article 22 – Protection against arrest', query: 'Article 22 protection against arrest and detention' },
      { id: 12, name: 'Article 25 – Freedom of religion', query: 'Article 25 freedom of conscience and religion' },
      { id: 13, name: 'Article 32 – Constitutional remedies', query: 'Article 32 right to constitutional remedies writ jurisdiction Supreme Court' },
    ],
  },
  {
    category: 'Directive Principles (Part IV)',
    acts: [
      { id: 14, name: 'Article 38 – State to secure social order', query: 'Article 38 state to secure social order for welfare of people' },
      { id: 15, name: 'Article 39 – Certain policy principles', query: 'Article 39 directive principles equal pay equal work' },
      { id: 16, name: 'Article 44 – Uniform civil code', query: 'Article 44 uniform civil code in India' },
      { id: 17, name: 'Article 48A – Protection of environment', query: 'Article 48A protection and improvement of environment forests and wildlife' },
    ],
  },
  {
    category: 'High Court & Supreme Court Powers',
    acts: [
      { id: 18, name: 'Article 32 – Supreme Court writ jurisdiction', query: 'Article 32 Supreme Court writ jurisdiction enforcement fundamental rights' },
      { id: 19, name: 'Article 136 – Special leave to appeal (SLP)', query: 'Article 136 special leave petition SLP Supreme Court' },
      { id: 20, name: 'Article 141 – Law declared by Supreme Court', query: 'Article 141 law declared by Supreme Court binding on all courts' },
      { id: 21, name: 'Article 226 – High Court writ jurisdiction', query: 'Article 226 High Court writ jurisdiction certiorari mandamus habeas corpus' },
      { id: 22, name: 'Article 227 – Superintendence over subordinate courts', query: 'Article 227 superintendence of High Court over subordinate courts' },
    ],
  },
  {
    category: 'Criminal Law – IPC Sections',
    acts: [
      { id: 23, name: 'Section 302 IPC – Murder', query: 'Section 302 IPC punishment for murder' },
      { id: 24, name: 'Section 307 IPC – Attempt to murder', query: 'Section 307 IPC attempt to commit murder' },
      { id: 25, name: 'Section 376 IPC – Rape', query: 'Section 376 IPC punishment for rape' },
      { id: 26, name: 'Section 420 IPC – Cheating', query: 'Section 420 IPC cheating dishonestly inducing delivery of property' },
      { id: 27, name: 'Section 498A IPC – Cruelty to wife', query: 'Section 498A IPC husband or relative subjecting wife to cruelty' },
    ],
  },
  {
    category: 'Code of Criminal Procedure (CrPC)',
    acts: [
      { id: 28, name: 'Section 154 CrPC – FIR', query: 'Section 154 CrPC first information report FIR' },
      { id: 29, name: 'Section 161 CrPC – Statement of witnesses', query: 'Section 161 CrPC examination of witnesses by police' },
      { id: 30, name: 'Section 437 CrPC – Bail in bailable offences', query: 'Section 437 CrPC bail bailable non-bailable offences' },
      { id: 31, name: 'Section 482 CrPC – High Court inherent powers', query: 'Section 482 CrPC inherent powers of High Court to quash FIR' },
    ],
  },
];

export default function Acts() {
  const [selectedAct, setSelectedAct] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [customQuery, setCustomQuery] = useState('');
  const [expandedCategories, setExpandedCategories] = useState({ 0: true });

  const handleActClick = async (act) => {
    setSelectedAct(act);
    setLoading(true);
    setResult(null);
    try {
      const data = await legalQuery(act.query);
      setResult(data);
    } catch (error) {
      console.error('Error:', error);
      setResult({ answer: 'Error fetching data. Please try again.' });
    } finally {
      setLoading(false);
    }
  };

  const handleCustomSearch = async (e) => {
    e.preventDefault();
    if (!customQuery.trim()) return;

    setSelectedAct({ name: `Custom: ${customQuery}`, query: customQuery });
    setLoading(true);
    setResult(null);
    try {
      const data = await legalQuery(customQuery);
      setResult(data);
    } catch (error) {
      console.error('Error:', error);
      setResult({ answer: 'Error fetching data. Please try again.' });
    } finally {
      setLoading(false);
    }
  };

  const toggleCategory = (idx) => {
    setExpandedCategories((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-gray-50 py-12">
      <div className="max-w-6xl mx-auto px-4">
        <h1 className="text-4xl font-bold text-gray-900 mb-2 text-center">
          Constitutional Articles &amp; Legal Acts
        </h1>
        <p className="text-center text-gray-500 mb-8">
          Browse common articles and IPC sections, or type any custom query below
        </p>

        <div className="grid md:grid-cols-3 gap-6">
          {/* LEFT PANEL */}
          <div className="md:col-span-1 space-y-4">
            {/* Custom Search (primary) */}
            <Card className="border-2 border-blue-400 shadow-md">
              <h2 className="text-xl font-semibold text-blue-700 mb-1 flex items-center gap-2">
                <Plus className="h-5 w-5" /> Custom Query
              </h2>
              <p className="text-xs text-gray-500 mb-3">
                Type any article, section, or legal topic you want to research
              </p>
              <form onSubmit={handleCustomSearch} className="space-y-3">
                <Input
                  type="text"
                  placeholder="e.g. Section 420 IPC cheating, Article 21 right to life…"
                  value={customQuery}
                  onChange={(e) => setCustomQuery(e.target.value)}
                />
                <Button type="submit" className="w-full flex items-center justify-center gap-2">
                  <Search className="h-4 w-4" />
                  Search
                </Button>
              </form>
            </Card>

            {/* Categorised Quick Access */}
            <Card>
              <h2 className="text-lg font-semibold text-gray-800 mb-3">Quick Access</h2>
              <div className="space-y-3">
                {ACT_CATEGORIES.map((cat, idx) => (
                  <div key={idx} className="border rounded-lg overflow-hidden">
                    <button
                      onClick={() => toggleCategory(idx)}
                      className="w-full flex items-center justify-between px-3 py-2 bg-gray-100 hover:bg-gray-200 text-sm font-semibold text-gray-700 transition"
                    >
                      <span>{cat.category}</span>
                      {expandedCategories[idx] ? (
                        <ChevronUp className="h-4 w-4" />
                      ) : (
                        <ChevronDown className="h-4 w-4" />
                      )}
                    </button>
                    {expandedCategories[idx] && (
                      <div className="bg-white divide-y">
                        {cat.acts.map((act) => (
                          <button
                            key={act.id}
                            onClick={() => handleActClick(act)}
                            className={`w-full text-left px-3 py-2 text-xs transition flex items-center gap-2 ${selectedAct?.id === act.id
                                ? 'bg-blue-50 text-blue-700 font-semibold'
                                : 'text-gray-600 hover:bg-gray-50'
                              }`}
                          >
                            <Scale className="h-3 w-3 flex-shrink-0" />
                            {act.name}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* RIGHT PANEL – Results */}
          <div className="md:col-span-2">
            {loading ? (
              <Card className="flex flex-col items-center justify-center h-64 gap-3">
                <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
                <p className="text-gray-500 text-sm">Fetching legal information…</p>
              </Card>
            ) : result ? (
              <Card>
                <h2 className="text-2xl font-bold text-gray-800 mb-6">
                  {selectedAct?.name}
                </h2>
                <div className="prose max-w-none">
                  <div className="whitespace-pre-wrap text-gray-700 leading-relaxed">
                    {result.answer}
                  </div>
                </div>
              </Card>
            ) : (
              <Card className="flex flex-col items-center justify-center h-64 text-gray-400 gap-3">
                <Scale className="h-12 w-12 opacity-30" />
                <p>Select an article from the list or type a custom query</p>
              </Card>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
