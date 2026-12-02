import { GraduationCap, Scale, UsersRound } from 'lucide-react';
import { cn } from '@/utils/cn';

const MODES = [
  { value: 'student', label: 'Student', icon: GraduationCap, description: 'Clear concepts and key takeaways' },
  { value: 'advocate', label: 'Advocate', icon: Scale, description: 'Precise legal analysis and posture' },
  { value: 'client', label: 'Client', icon: UsersRound, description: 'Plain-language practical meaning' },
];

export default function AnswerModeSelector({ value = 'student', onChange, disabled = false, className }) {
  return (
    <div className={cn('flex flex-wrap items-center gap-2', className)}>
      <span className="text-xs font-medium text-slate-500">Explain for:</span>
      <div className="inline-flex flex-wrap gap-1 rounded-xl border border-surface-border bg-surface-raised/60 p-1" role="radiogroup" aria-label="Answer audience">
        {MODES.map(({ value: mode, label, icon: Icon, description }) => {
          const selected = value === mode;
          return (
            <button
              key={mode}
              type="button"
              role="radio"
              aria-checked={selected}
              title={description}
              disabled={disabled}
              onClick={() => !selected && onChange?.(mode)}
              className={cn(
                'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50',
                selected ? 'bg-primary-600 text-white shadow-sm' : 'text-slate-400 hover:bg-surface-muted hover:text-slate-200',
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              {label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
