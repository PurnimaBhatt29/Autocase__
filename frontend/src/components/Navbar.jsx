import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Scale, LogOut, Search, GitCompare, BookOpen, MessageSquare, FileSearch, LibraryBig, Home, Menu, X, ChevronDown } from 'lucide-react';
import { supabase } from '@/services/supabase';
import { cn } from '@/utils/cn';

const NAV_LINKS = [
  { to: '/',        label: 'Home',    icon: Home },
  { to: '/search',  label: 'Search',  icon: Search },
  { to: '/compare', label: 'Compare', icon: GitCompare },
  { to: '/acts',    label: 'Acts',    icon: BookOpen },
  { to: '/documents', label: 'Documents', icon: FileSearch },
  { to: '/workspace', label: 'Workspace', icon: LibraryBig },
  { to: '/chat',    label: 'Chat',    icon: MessageSquare },
];

export default function Navbar({ session }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const handleLogout = async () => {
    await supabase.auth.signOut();
    navigate('/login');
  };

  const initials = session?.user?.email
    ? session.user.email.slice(0, 2).toUpperCase()
    : 'U';

  return (
    <nav className="sticky top-0 z-50 glass border-b border-surface-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">

          {/* Logo */}
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-9 h-9 rounded-xl bg-primary-600 flex items-center justify-center shadow-glow-sm group-hover:shadow-glow transition-all duration-300">
              <Scale className="h-5 w-5 text-white" />
            </div>
            <span className="text-xl font-bold text-white tracking-tight">
              Auto<span className="gradient-text">Case</span>
            </span>
          </Link>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-1">
            {NAV_LINKS.map(({ to, label, icon: Icon }) => {
              const active = location.pathname === to;
              return (
                <Link
                  key={to}
                  to={to}
                  className={cn(
                    'flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium transition-all duration-200',
                    active
                      ? 'bg-primary-600/20 text-primary-300 shadow-glow-sm'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-surface-raised'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
          </div>

          {/* Right side */}
          <div className="flex items-center gap-3">
            {session && (
              <div className="relative hidden md:block">
                <button
                  onClick={() => setUserMenuOpen(o => !o)}
                  className="flex items-center gap-2 pl-2 pr-3 py-1.5 rounded-xl bg-surface-raised border border-surface-border hover:border-primary-500/40 transition-all duration-200"
                >
                  <div className="w-7 h-7 rounded-lg bg-primary-600 flex items-center justify-center text-xs font-bold text-white">
                    {initials}
                  </div>
                  <span className="text-sm text-slate-300 max-w-[140px] truncate">
                    {session.user.email}
                  </span>
                  <ChevronDown className={cn('h-3.5 w-3.5 text-slate-500 transition-transform duration-200', userMenuOpen && 'rotate-180')} />
                </button>

                {userMenuOpen && (
                  <div className="absolute right-0 mt-2 w-48 bg-surface-card rounded-xl border border-surface-border shadow-card animate-slide-up">
                    <div className="p-1">
                      <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 text-sm text-slate-300 hover:text-white hover:bg-red-500/10 hover:text-red-400 rounded-lg transition-colors"
                      >
                        <LogOut className="h-4 w-4" />
                        Sign out
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Mobile hamburger */}
            <button
              onClick={() => setMobileOpen(o => !o)}
              className="md:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-surface-raised transition-colors"
              aria-label="Toggle menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile menu */}
      {mobileOpen && (
        <div className="md:hidden border-t border-surface-border bg-surface-card animate-slide-up">
          <div className="px-4 py-3 space-y-1">
            {NAV_LINKS.map(({ to, label, icon: Icon }) => {
              const active = location.pathname === to;
              return (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    'flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all',
                    active
                      ? 'bg-primary-600/20 text-primary-300'
                      : 'text-slate-400 hover:text-white hover:bg-surface-raised'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
            {session && (
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium text-red-400 hover:bg-red-500/10 transition-colors mt-2"
              >
                <LogOut className="h-4 w-4" />
                Sign out
              </button>
            )}
          </div>
        </div>
      )}
    </nav>
  );
}
