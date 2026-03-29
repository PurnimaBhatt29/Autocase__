import { cn } from '@/utils/cn';

export default function Input({ className, ...props }) {
  return (
    <input
      className={cn(
        'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition',
        className
      )}
      {...props}
    />
  );
}
