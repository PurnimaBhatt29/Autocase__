import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Scale, Loader2, Mail, Lock, User, ArrowRight, AlertCircle, CheckCircle2 } from 'lucide-react';
import { supabase } from '@/services/supabase';
import Button from '@/components/Button';
import Input from '@/components/Input';

export default function Signup() {
  const [formData, setFormData] = useState({ name: '', email: '', password: '', confirmPassword: '' });
  const [error, setError]     = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const set = (key) => (e) => setFormData(p => ({ ...p, [key]: e.target.value }));

  const handleSignup = async (e) => {
    e.preventDefault();
    setError(''); setMessage('');

    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match'); return;
    }
    if (formData.password.length < 6) {
      setError('Password must be at least 6 characters'); return;
    }

    setLoading(true);
    const { data, error } = await supabase.auth.signUp({
      email: formData.email,
      password: formData.password,
      options: { data: { full_name: formData.name } },
    });

    if (error) setError(error.message);
    else if (data.session) navigate('/');
    else setMessage('Account created! Check your email to confirm, then login.');

    setLoading(false);
  };

  return (
    <div className="min-h-screen animated-bg flex items-center justify-center p-4">
      {/* Background glow orbs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/3 right-1/4 w-96 h-96 bg-primary-600/10 rounded-full blur-3xl" />
        <div className="absolute bottom-1/3 left-1/4 w-80 h-80 bg-accent-500/5 rounded-full blur-3xl" />
      </div>

      <div className="relative w-full max-w-md animate-slide-up">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary-600 shadow-glow mb-4">
            <Scale className="h-8 w-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Create account</h1>
          <p className="text-slate-400 mt-1.5 text-sm">Join AutoCase — AI legal research platform</p>
        </div>

        {/* Card */}
        <div className="bg-surface-card rounded-2xl border border-surface-border shadow-card p-8">
          <form onSubmit={handleSignup} className="space-y-4">
            {error && (
              <div className="flex items-start gap-3 bg-red-500/10 border border-red-500/30 text-red-400 text-sm px-4 py-3 rounded-xl animate-fade-in">
                <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}
            {message && (
              <div className="flex items-start gap-3 bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm px-4 py-3 rounded-xl animate-fade-in">
                <CheckCircle2 className="h-4 w-4 mt-0.5 flex-shrink-0" />
                <span>{message}</span>
              </div>
            )}

            <Input
              label="Full name"
              value={formData.name}
              onChange={set('name')}
              placeholder="Priya Sharma"
              icon={<User className="h-4 w-4" />}
              required
            />

            <Input
              label="Email address"
              type="email"
              value={formData.email}
              onChange={set('email')}
              placeholder="you@example.com"
              icon={<Mail className="h-4 w-4" />}
              required
            />

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Password"
                type="password"
                value={formData.password}
                onChange={set('password')}
                placeholder="Min. 6 chars"
                icon={<Lock className="h-4 w-4" />}
                required
              />
              <Input
                label="Confirm password"
                type="password"
                value={formData.confirmPassword}
                onChange={set('confirmPassword')}
                placeholder="Repeat"
                icon={<Lock className="h-4 w-4" />}
                required
              />
            </div>

            <Button type="submit" className="w-full" size="lg" disabled={loading}>
              {loading
                ? <><Loader2 className="h-4 w-4 animate-spin" /> Creating account...</>
                : <><ArrowRight className="h-4 w-4" /> Create account</>
              }
            </Button>
          </form>

          <div className="mt-6 pt-6 border-t border-surface-border text-center">
            <p className="text-slate-500 text-sm">
              Already have an account?{' '}
              <Link to="/login" className="text-primary-400 hover:text-primary-300 font-medium transition-colors">
                Sign in
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
