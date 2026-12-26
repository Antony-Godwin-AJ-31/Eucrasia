'use client';

import { useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import {
  loginDeliveryPartner,
  registerDeliveryPartner,
} from '@/lib/api/deliveryPartners';
import { googleLogin } from '@/lib/api/auth';
import {
  Truck,
  AlertCircle,
  ArrowRight,
  Lock,
  Phone,
  User,
} from 'lucide-react';
import { GoogleLogin } from '@react-oauth/google';

const IS_DEV = process.env.NEXT_PUBLIC_APP_ENV === 'development';

export default function DeliveryPartnerLogin() {
  const router = useRouter();
  const [isLogin, setIsLogin] = useState(true);
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const pathname = usePathname();
  const locale = pathname ? pathname.split('/')[1] || 'en' : 'en';

  const handleGoogleSuccess = async (credentialResponse: any) => {
    setLoading(true);
    setError('');
    try {
      if (!credentialResponse?.credential) throw new Error('No Google credential received');
      const res = await googleLogin(credentialResponse.credential, 'delivery_partner');
      if (res?.access_token) {
        localStorage.setItem('partner_access_token', res.access_token);
      }
      if (res?.user_id) {
        localStorage.setItem('dp_id', res.user_id);
      }
      router.push(`/${locale}/delivery-partner/dashboard`);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail || 'Google sign-in could not be completed. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      if (isLogin) {
        await loginDeliveryPartner(phone, password);
      } else {
        await registerDeliveryPartner({ full_name: name, name, phone, password });
      }
      router.push(`/${locale}/delivery-partner/dashboard`);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          'Authentication failed. Verify your phone number and password.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleQuickDemoPartner = async () => {
    if (!IS_DEV) return;
    setLoading(true);
    setError('');
    try {
      try {
        await loginDeliveryPartner('+91-9876543210', 'demo_password_123');
      } catch {
        await registerDeliveryPartner({
          full_name: 'Dev Fleet Partner',
          phone: '+91-9876543210',
          password: 'demo_password_123',
        });
      }
      router.push(`/${locale}/delivery-partner/dashboard`);
    } catch {
      setError('Could not sign in with dev test partner credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl p-8 shadow-sm">
        <div className="flex justify-center mb-5">
          <div className="bg-teal-50 border border-teal-200 p-3.5 rounded-2xl">
            <Truck className="w-7 h-7 text-teal-700" />
          </div>
        </div>

        <h1 className="text-2xl font-bold text-center text-slate-900 mb-1">
          Delivery Partner Portal
        </h1>
        <p className="text-slate-600 text-xs text-center mb-6">
          {isLogin
            ? 'Sign in to manage pharmacy pickups and patient medicine deliveries'
            : 'Register as a verified Eucrasia medicine delivery partner'}
        </p>

        <div className="flex bg-slate-100 p-1 rounded-xl mb-5 border border-slate-200">
          <button
            type="button"
            onClick={() => {
              setIsLogin(true);
              setError('');
            }}
            className={`flex-1 py-2 text-xs font-semibold rounded-lg transition-colors ${
              isLogin ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setIsLogin(false);
              setError('');
            }}
            className={`flex-1 py-2 text-xs font-semibold rounded-lg transition-colors ${
              !isLogin ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Register
          </button>
        </div>

        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-800 p-3 rounded-xl mb-5 text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {!isLogin && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Full Name *
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Enter full name"
                  className="w-full pl-9 pr-3 py-2.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Phone Number *
            </label>
            <div className="relative">
              <Phone className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+91-9876543210"
                className="w-full pl-9 pr-3 py-2.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Password *
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="w-full pl-9 pr-3 py-2.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loading ? 'Signing in...' : isLogin ? 'Sign In' : 'Create Partner Account'}
            {!loading && <ArrowRight className="w-4 h-4" />}
          </button>
        </form>

        <div className="relative my-5">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-slate-200" />
          </div>
          <div className="relative flex justify-center text-xs uppercase">
            <span className="bg-white px-2 text-slate-400">Or Continue With</span>
          </div>
        </div>

        <div className="flex justify-center">
          <GoogleLogin
            onSuccess={handleGoogleSuccess}
            onError={() => setError('Google sign-in was cancelled or failed.')}
            shape="pill"
            size="large"
            text="continue_with"
          />
        </div>

        {IS_DEV && (
          <div className="mt-6 pt-4 border-t border-slate-200 text-center">
            <p className="text-[11px] font-semibold uppercase text-slate-400 mb-2">
              Development Environment Helper
            </p>
            <button
              type="button"
              onClick={handleQuickDemoPartner}
              disabled={loading}
              className="w-full py-2 bg-slate-100 hover:bg-slate-200 border border-slate-300 text-slate-800 text-xs font-semibold rounded-xl"
            >
              Sign In as Dev Test Partner (+91-9876543210)
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
