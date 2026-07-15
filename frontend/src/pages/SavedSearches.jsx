import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getSavedSearches, deleteSavedSearch } from '../services/api';
import { Bookmark, Trash2, Search, RefreshCw } from 'lucide-react';

export default function SavedSearches() {
  const [searches, setSearches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getSavedSearches();
      setSearches(Array.isArray(data) ? data : []);
    } catch (e) {
      setError('Failed to load saved searches.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async (id) => {
    try {
      await deleteSavedSearch(id);
      setSearches(prev => prev.filter(s => s.id !== id));
    } catch {
      alert('Could not delete search.');
    }
  };

  const handleRerun = (query) => {
    navigate(`/search?q=${encodeURIComponent(query)}`);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <div className="flex items-center gap-3 mb-6">
        <Bookmark className="h-6 w-6 text-primary-400" />
        <h1 className="text-2xl font-semibold text-white">Saved Searches</h1>
      </div>

      {loading && (
        <p className="text-slate-400 text-sm">Loading saved searches...</p>
      )}
      {error && (
        <p className="text-red-400 text-sm">{error}</p>
      )}
      {!loading && searches.length === 0 && (
        <div className="bg-surface-2 rounded-xl p-8 text-center">
          <Bookmark className="h-10 w-10 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No saved searches yet.</p>
          <p className="text-slate-500 text-sm mt-1">
            Save a search from the Search page to see it here.
          </p>
        </div>
      )}

      <div className="space-y-3">
        {searches.map((s) => (
          <div
            key={s.id}
            className="bg-surface-2 border border-white/5 rounded-xl p-4 flex items-start justify-between gap-4"
          >
            <div className="flex-1 min-w-0">
              <p className="text-white font-medium truncate">{s.query}</p>
              {s.label && (
                <span className="text-xs text-primary-400 bg-primary-900/30 px-2 py-0.5 rounded-full mt-1 inline-block">
                  {s.label}
                </span>
              )}
              <p className="text-slate-500 text-xs mt-1">
                {new Date(s.created_at).toLocaleString()}
              </p>
            </div>
            <div className="flex gap-2 flex-shrink-0">
              <button
                onClick={() => handleRerun(s.query)}
                className="p-2 rounded-lg bg-primary-700/20 hover:bg-primary-700/40 text-primary-400 transition"
                title="Re-run search"
              >
                <RefreshCw className="h-4 w-4" />
              </button>
              <button
                onClick={() => handleDelete(s.id)}
                className="p-2 rounded-lg bg-red-700/10 hover:bg-red-700/30 text-red-400 transition"
                title="Delete"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
