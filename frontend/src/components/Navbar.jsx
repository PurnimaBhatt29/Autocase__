import { Link, useNavigate } from 'react-router-dom';
import { Scale, LogOut } from 'lucide-react';
import { supabase } from '@/services/supabase';

export default function Navbar({ session }) {
  const navigate = useNavigate();

  const handleLogout = async () => {
    await supabase.auth.signOut();
    navigate('/login');
  };

  return (
    <nav className="bg-gradient-to-r from-blue-900 to-blue-700 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <Link to="/" className="flex items-center space-x-2">
            <Scale className="h-8 w-8" />
            <span className="text-2xl font-bold">AutoCase</span>
          </Link>

          <div className="flex items-center space-x-6">
            <Link to="/" className="hover:text-blue-200 transition">Home</Link>
            <Link to="/search" className="hover:text-blue-200 transition">Search</Link>
            <Link to="/compare" className="hover:text-blue-200 transition">Compare</Link>
            <Link to="/acts" className="hover:text-blue-200 transition">Acts</Link>
            <Link to="/chat" className="hover:text-blue-200 transition">Chat</Link>

            {session && (
              <div className="flex items-center gap-4">
                <span className="text-blue-200 text-sm">{session.user.email}</span>
                <button
                  onClick={handleLogout}
                  className="flex items-center space-x-1 hover:text-blue-200 transition"
                >
                  <LogOut className="h-4 w-4" />
                  <span>Logout</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
