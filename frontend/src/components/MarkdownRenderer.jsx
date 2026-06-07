import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export default function MarkdownRenderer({ content }) {
  return (
    <div className="prose-dark text-slate-300 leading-relaxed space-y-1">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => (
            <h1 className="text-2xl font-bold text-slate-100 mt-8 mb-4 pb-2 border-b border-surface-border">
              {children}
            </h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-xl font-bold text-slate-100 mt-6 mb-3 flex items-center gap-2">
              <span className="w-1 h-5 bg-primary-500 rounded-full inline-block flex-shrink-0" />
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-base font-semibold text-slate-200 mt-5 mb-2">{children}</h3>
          ),
          p: ({ children }) => (
            <p className="text-slate-300 leading-[1.8] mb-4">{children}</p>
          ),
          ul: ({ children }) => (
            <ul className="space-y-1.5 mb-4 pl-2">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="space-y-1.5 mb-4 pl-2 list-decimal list-inside">{children}</ol>
          ),
          li: ({ children }) => (
            <li className="flex items-start gap-2 text-slate-300 leading-relaxed">
              <span className="mt-2 w-1.5 h-1.5 bg-primary-400 rounded-full flex-shrink-0" />
              <span>{children}</span>
            </li>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-slate-100">{children}</strong>
          ),
          em: ({ children }) => (
            <em className="italic text-slate-400">{children}</em>
          ),
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-primary-500 pl-5 py-3 my-4 bg-primary-500/5 rounded-r-xl text-slate-400 italic">
              {children}
            </blockquote>
          ),
          code: ({ inline, children }) =>
            inline ? (
              <code className="bg-surface-raised text-primary-300 px-2 py-0.5 rounded-md text-sm font-mono border border-surface-border">
                {children}
              </code>
            ) : (
              <pre className="bg-surface rounded-xl border border-surface-border p-5 overflow-x-auto my-4 text-sm font-mono">
                <code className="text-emerald-300">{children}</code>
              </pre>
            ),
          table: ({ children }) => (
            <div className="overflow-x-auto my-5 rounded-xl border border-surface-border">
              <table className="min-w-full text-sm">{children}</table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-primary-600/20 border-b border-surface-border">{children}</thead>
          ),
          tbody: ({ children }) => (
            <tbody className="divide-y divide-surface-border">{children}</tbody>
          ),
          tr: ({ children }) => (
            <tr className="hover:bg-surface-raised/50 transition-colors">{children}</tr>
          ),
          th: ({ children }) => (
            <th className="px-5 py-3 text-left font-semibold text-primary-300 whitespace-nowrap">{children}</th>
          ),
          td: ({ children }) => (
            <td className="px-5 py-3 text-slate-300">{children}</td>
          ),
          hr: () => <hr className="my-6 border-surface-border" />,
          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary-400 hover:text-primary-300 underline underline-offset-2 decoration-primary-400/40 hover:decoration-primary-300 transition-colors"
            >
              {children}
            </a>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
