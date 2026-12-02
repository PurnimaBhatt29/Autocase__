import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { supabase } from './services/supabase';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Search from './pages/Search';
import Compare from './pages/Compare';
import Acts from './pages/Acts';
import Chat from './pages/Chat';
import Documents from './pages/Documents';
import Workspace from './pages/Workspace';
import { Scale } from 'lucide-react';

function ProtectedRoute({ children, session, loading }) {
  if (loading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-surface gap-4">
        <div className="w-12 h-12 rounded-2xl bg-primary-600 flex items-center justify-center shadow-glow animate-pulse">
          <Scale className="h-6 w-6 text-white" />
        </div>
        <p className="text-slate-400 text-sm animate-pulse">Loading AutoCase...</p>
      </div>
    );
  }
  return session ? children : <Navigate to="/login" />;
}

function App() {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session);
      setLoading(false);
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session);
    });

    return () => subscription.unsubscribe();
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={session ? <Navigate to="/" /> : <Login />} />
        <Route path="/signup" element={session ? <Navigate to="/" /> : <Signup />} />

        <Route
          path="/*"
          element={
            <ProtectedRoute session={session} loading={loading}>
              <div className="min-h-screen bg-surface">
                <Navbar session={session} />
                <Routes>
                  <Route path="/" element={<Home />} />
                  <Route path="/search" element={<Search />} />
                  <Route path="/compare" element={<Compare />} />
                  <Route path="/acts" element={<Acts />} />
                  <Route path="/documents" element={<Documents />} />
                  <Route path="/workspace" element={<Workspace />} />
                  <Route path="/chat" element={<Chat />} />
                </Routes>
              </div>
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
