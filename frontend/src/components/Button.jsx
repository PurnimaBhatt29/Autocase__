import { cn } from '@/utils/cn';

export default function Button({ children, variant = 'primary', size = 'md', className, ...props }) {
  const base = [
    'inline-flex items-center justify-center gap-2 font-semibold rounded-xl',
    'transition-all duration-200 focus-visible:outline-none focus-visible:ring-2',
    'focus-visible:ring-primary-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface',
    'disabled:opacity-40 disabled:cursor-not-allowed disabled:pointer-events-none',
    'active:scale-[0.97]',
  ].join(' ');

  const sizes = {
    sm:  'px-3 py-1.5 text-sm',
    md:  'px-5 py-2.5 text-sm',
    lg:  'px-7 py-3.5 text-base',
    xl:  'px-8 py-4 text-lg',
    icon:'p-2.5',
  };

  const variants = {
    primary:   'bg-primary-600 hover:bg-primary-500 text-white shadow-glow-sm hover:shadow-glow',
    secondary: 'bg-surface-raised hover:bg-surface-muted text-slate-200 border border-surface-border',
    outline:   'border border-primary-500/50 text-primary-300 hover:bg-primary-500/10 hover:border-primary-400',
    ghost:     'text-slate-300 hover:text-white hover:bg-surface-raised',
    danger:    'bg-red-600/90 hover:bg-red-500 text-white',
    success:   'bg-emerald-600/90 hover:bg-emerald-500 text-white',
  };

  return (
    <button
      className={cn(base, sizes[size] ?? sizes.md, variants[variant] ?? variants.primary, className)}
      {...props}
    >
      {children}
    </button>
  );
}
