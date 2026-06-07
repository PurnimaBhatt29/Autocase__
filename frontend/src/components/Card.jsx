import { cn } from '@/utils/cn';

export default function Card({ children, className, hover = false, glow = false, ...props }) {
  return (
    <div
      className={cn(
        'bg-surface-card rounded-2xl border border-surface-border shadow-card',
        'transition-all duration-300',
        hover && 'hover:shadow-card-hover hover:border-primary-500/30 hover:-translate-y-0.5 cursor-pointer',
        glow && 'glow-border',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
