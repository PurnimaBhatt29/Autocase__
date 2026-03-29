import { cn } from '@/utils/cn';

export default function Card({ children, className, ...props }) {
  return (
    <div
      className={cn(
        'bg-white rounded-xl shadow-lg p-6 border border-gray-100',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
