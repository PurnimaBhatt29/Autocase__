import { useState } from 'react';
import { ChevronDown, ChevronUp, Clock3, ExternalLink, Loader2, ShieldCheck } from 'lucide-react';
import { getCaseTimeline } from '@/services/api';
import Button from '@/components/Button';

function timelineError(error) {
  return error?.response?.data?.detail || error?.message || 'Could not retrieve a verified case timeline.';
}

export default function CaseTimeline({ caseName, sourceUrl }) {
  const [expanded, setExpanded] = useState(false);
  const [timeline, setTimeline] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const toggleTimeline = async () => {
    if (expanded) {
      setExpanded(false);
      return;
    }
    setExpanded(true);
    if (timeline || loading) return;
    setLoading(true);
    setError('');
    try {
      setTimeline(await getCaseTimeline(caseName, sourceUrl));
    } catch (requestError) {
      setError(timelineError(requestError));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <Button type="button" variant="outline" size="sm" onClick={toggleTimeline} disabled={!caseName || !sourceUrl || loading}>
        {loading
          ? <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Timeline</>
          : <><Clock3 className="h-3.5 w-3.5" /> Timeline {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}</>
        }
      </Button>

      {expanded && (
        <div className="mt-5 rounded-2xl border border-cyan-500/20 bg-cyan-500/[0.035] p-4 sm:p-5 animate-slide-up">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-cyan-500/10 flex items-center justify-center flex-shrink-0"><Clock3 className="h-4.5 w-4.5 text-cyan-400" /></div>
            <div>
              <h3 className="text-sm font-semibold text-slate-100">Source verified case timeline</h3>
              <p className="text-xs text-slate-500 mt-1">Only dated procedural events explicitly stated in the verified judgment are shown.</p>
            </div>
          </div>

          {loading && <div className="mt-5 flex items-center gap-2 text-sm text-slate-400"><Loader2 className="h-4 w-4 animate-spin text-cyan-400" />Reading the verified judgment history...</div>}
          {error && <p className="mt-5 text-sm text-red-400">{error}</p>}

          {timeline && !loading && (
            <>
              {timeline.message && <p className="mt-4 text-xs text-slate-400">{timeline.message}</p>}
              {timeline.events?.length > 0 && (
                <div className="relative mt-5 space-y-0">
                  {timeline.events.map((event, index) => (
                    <div key={event.event_id} className="relative pl-8 pb-6 last:pb-0">
                      {index < timeline.events.length - 1 && <span className="absolute left-[0.45rem] top-4 bottom-0 w-px bg-cyan-500/25" />}
                      <span className="absolute left-0 top-1.5 w-4 h-4 rounded-full border-2 border-cyan-400 bg-surface-card" />
                      <div className="rounded-xl border border-surface-border bg-surface-card/70 p-3.5">
                        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-1.5">
                          <div>
                            <p className="text-sm font-medium text-slate-200">{event.event_type}</p>
                            <p className="text-xs text-cyan-300 mt-0.5">{event.date} · {event.court}</p>
                          </div>
                          <span className="text-[11px] uppercase tracking-wide text-slate-500">{event.stage}</span>
                        </div>
                        <p className="text-xs text-slate-400 mt-2 leading-relaxed">{event.description}</p>
                        <p className="text-xs text-slate-300 mt-2"><span className="text-slate-500">Outcome: </span>{event.outcome}</p>
                        <div className="mt-3 pt-3 border-t border-surface-border flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400"><ShieldCheck className="h-3 w-3" />{event.reference_type}</span>
                          <a href={event.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[11px] text-primary-400 hover:text-primary-300"><ExternalLink className="h-3 w-3" />{event.source_location}</a>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {timeline.unavailable_stages?.length > 0 && (
                <div className="mt-5 space-y-2">
                  {timeline.unavailable_stages.map((stage) => (
                    <div key={stage.stage} className="rounded-xl border border-dashed border-slate-600/60 bg-surface-raised/30 p-3">
                      <p className="text-xs font-medium text-slate-300">{stage.stage}</p>
                      <p className="text-xs text-slate-500 mt-1 leading-relaxed">{stage.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
