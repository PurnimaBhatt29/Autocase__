import { useState } from 'react';
import { GitCompare, Loader2 } from 'lucide-react';
import { compareCases } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';

export default function Compare() {
  const [case1, setCase1] = useState('');
  const [case2, setCase2] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleCompare = async (e) => {
    e.preventDefault();
    if (!case1.trim() || !case2.trim()) return;

    setLoading(true);
    try {
      const data = await compareCases(case1, case2);
      setResult(data);
    } catch (error) {
      console.error('Comparison error:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-gray-50 py-12">
      <div className="max-w-5xl mx-auto px-4">
        <h1 className="text-4xl font-bold text-gray-900 mb-8 text-center">
          Compare Legal Cases
        </h1>

        <Card className="mb-8">
          <form onSubmit={handleCompare} className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Case 1
                </label>
                <Input
                  value={case1}
                  onChange={(e) => setCase1(e.target.value)}
                  placeholder="Enter first case name..."
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Case 2
                </label>
                <Input
                  value={case2}
                  onChange={(e) => setCase2(e.target.value)}
                  placeholder="Enter second case name..."
                />
              </div>
            </div>

            <Button type="submit" disabled={loading} className="w-full flex items-center justify-center gap-2">
              {loading ? (
                <Loader2 className="h-5 w-5 animate-spin" />
              ) : (
                <>
                  <GitCompare className="h-5 w-5" />
                  Compare Cases
                </>
              )}
            </Button>
          </form>
        </Card>

        {result && (
          <Card>
            <h2 className="text-2xl font-bold text-gray-800 mb-6">Comparison Results</h2>
            <div className="prose max-w-none">
              <div className="whitespace-pre-wrap text-gray-700 leading-relaxed">
                {result.answer}
              </div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
