import os
import json

base_dir = r"d:\Eucrasia\frontend"

files = {
    "src/components/ui/index.ts": """export * from './Button';
export * from './Badge';
export * from './Input';
export * from './Spinner';
export * from './Skeleton';
export * from './Toast';
export * from './Modal';
export * from './Drawer';""",
    "src/components/ui/Button.tsx": """import React from 'react';
import { Spinner } from './Spinner';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'accent' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className = '', variant = 'primary', size = 'md', isLoading = false, children, disabled, ...props }, ref) => {
    const baseStyles = 'inline-flex items-center justify-center font-medium rounded-lg transition-colors focus:outline-none focus:ring-2 focus:ring-pb-400 focus:ring-offset-2 focus:ring-offset-pb-900 disabled:opacity-50 disabled:pointer-events-none';
    
    const variants = {
      primary: 'bg-pb-500 hover:bg-pb-400 text-white',
      secondary: 'border border-border-subtle bg-surface-1 hover:bg-surface-2 text-text-primary',
      ghost: 'bg-transparent text-text-secondary hover:text-text-primary',
      accent: 'bg-ga-500 hover:bg-ga-400 text-white',
      danger: 'bg-red-700 hover:bg-red-600 text-white',
    };
    
    const sizes = {
      sm: 'h-8 px-3 text-sm',
      md: 'h-10 px-4 py-2',
      lg: 'h-12 px-6 text-lg',
    };
    
    return (
      <button
        ref={ref}
        disabled={disabled || isLoading}
        className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
        {...props}
      >
        {isLoading && <Spinner className="mr-2 h-4 w-4" />}
        {children}
      </button>
    );
  }
);
Button.displayName = 'Button';""",
    "src/components/ui/Spinner.tsx": """import React from 'react';

export const Spinner = ({ className = '' }: { className?: string }) => (
  <svg className={`animate-spin ${className}`} xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
  </svg>
);""",
    "src/components/ui/Badge.tsx": """import React from 'react';

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'success' | 'warning' | 'error';
}

export const Badge: React.FC<BadgeProps> = ({ variant = 'default', className = '', children, ...props }) => {
  const variants = {
    default: 'bg-pb-800 text-text-secondary border-border-subtle',
    success: 'bg-ga-600 text-white border-ga-500',
    warning: 'bg-yellow-600 text-white border-yellow-500',
    error: 'bg-red-900 text-white border-red-700',
  };
  
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${variants[variant]} ${className}`} {...props}>
      {children}
    </span>
  );
};""",
    "src/components/ui/Input.tsx": """import React from 'react';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className = '', label, error, id, ...props }, ref) => {
    const generatedId = id || Math.random().toString(36).substring(7);
    
    return (
      <div className="w-full">
        {label && (
          <label htmlFor={generatedId} className="block text-sm font-medium text-text-secondary mb-1">
            {label}
          </label>
        )}
        <input
          id={generatedId}
          ref={ref}
          className={`w-full bg-pb-800 border border-border-subtle rounded-lg px-3 py-2 text-text-primary focus:outline-none focus:ring-2 focus:ring-pb-400 disabled:opacity-50 ${
            error ? 'border-red-500 focus:ring-red-500' : ''
          } ${className}`}
          {...props}
        />
        {error && <p className="mt-1 text-sm text-red-500">{error}</p>}
      </div>
    );
  }
);
Input.displayName = 'Input';""",
    "src/components/ui/Skeleton.tsx": """import React from 'react';

interface SkeletonProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'line' | 'rectangle' | 'circle';
}

export const Skeleton: React.FC<SkeletonProps> = ({ variant = 'line', className = '', ...props }) => {
  const variants = {
    line: 'h-4 w-full rounded',
    rectangle: 'h-32 w-full rounded-xl',
    circle: 'h-12 w-12 rounded-full',
  };
  
  return (
    <div
      className={`animate-pulse bg-gradient-to-r from-pb-800 to-pb-700 ${variants[variant]} ${className}`}
      {...props}
    />
  );
};""",
    "src/components/ui/Toast.tsx": """import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useToastStore } from '@/stores/toastStore';
import { useReducedMotion } from 'framer-motion';

export const ToastContainer = () => {
  const { toasts, removeToast } = useToastStore();
  const shouldReduceMotion = useReducedMotion();

  React.useEffect(() => {
    toasts.forEach((toast) => {
      const timer = setTimeout(() => {
        removeToast(toast.id);
      }, 5000);
      return () => clearTimeout(timer);
    });
  }, [toasts, removeToast]);

  return (
    <div className="fixed top-4 right-4 z-50 flex flex-col gap-2" aria-live="polite">
      <AnimatePresence>
        {toasts.map((toast) => (
          <motion.div
            key={toast.id}
            initial={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, x: 50 }}
            animate={{ opacity: 1, x: 0 }}
            exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, x: 50, transition: { duration: 0.2 } }}
            className={`p-4 rounded-lg bg-pb-800 border-l-4 shadow-lg text-text-primary min-w-[300px] flex justify-between items-start ${
              toast.variant === 'success' ? 'border-l-ga-500' :
              toast.variant === 'error' ? 'border-l-red-500' :
              toast.variant === 'warning' ? 'border-l-yellow-500' :
              'border-l-pb-300'
            }`}
          >
            <p className="text-sm">{toast.message}</p>
            <button onClick={() => removeToast(toast.id)} className="text-text-muted hover:text-white" aria-label="Close">
              &times;
            </button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
};""",
    "src/components/ui/Modal.tsx": """import React, { useEffect, useRef } from 'react';
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion';
import { useModal } from '@/lib/hooks/useModal';

export const Modal = () => {
  const { isModalOpen, modalContent, closeModal } = useModal();
  const shouldReduceMotion = useReducedMotion();
  const modalRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeModal();
    };
    if (isModalOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleKeyDown);
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isModalOpen, closeModal]);

  return (
    <AnimatePresence>
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={closeModal}
          />
          <motion.div
            ref={modalRef}
            initial={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.95 }}
            className="relative bg-pb-800 border border-border-subtle rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto flex flex-col"
            role="dialog"
            aria-modal="true"
          >
            <div className="p-4 flex justify-end absolute right-0 top-0">
              <button onClick={closeModal} className="text-text-muted hover:text-white" aria-label="Close modal">
                &times;
              </button>
            </div>
            <div className="p-6">
              {modalContent}
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};""",
    "src/components/ui/Drawer.tsx": """import React, { useEffect } from 'react';
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion';
import { useDrawer } from '@/lib/hooks/useDrawer';
import { useMediaQuery } from '@/lib/hooks/useMediaQuery';

export const Drawer = () => {
  const { isDrawerOpen, drawerContent, closeDrawer } = useDrawer();
  const isDesktop = useMediaQuery('(min-width: 768px)');
  const shouldReduceMotion = useReducedMotion();

  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeDrawer();
    };
    if (isDrawerOpen) {
      window.addEventListener('keydown', handleEscape);
      document.body.style.overflow = 'hidden';
    }
    return () => {
      window.removeEventListener('keydown', handleEscape);
      document.body.style.overflow = 'unset';
    };
  }, [isDrawerOpen, closeDrawer]);

  const variants = isDesktop
    ? { hidden: { x: '100%' }, visible: { x: 0 } }
    : { hidden: { y: '100%' }, visible: { y: 0 } };

  return (
    <AnimatePresence>
      {isDrawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={closeDrawer}
          />
          <motion.div
            initial={shouldReduceMotion ? { opacity: 0 } : variants.hidden}
            animate={shouldReduceMotion ? { opacity: 1 } : variants.visible}
            exit={shouldReduceMotion ? { opacity: 0 } : variants.hidden}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            className="relative bg-pb-800 border-l border-border-subtle w-full md:w-[480px] h-full shadow-2xl flex flex-col pt-16 md:pt-0"
            role="dialog"
            aria-modal="true"
          >
            <div className="p-4 flex justify-between items-center border-b border-border-subtle">
              <h2 className="text-lg font-semibold text-text-primary">Menu</h2>
              <button onClick={closeDrawer} className="text-text-muted hover:text-white" aria-label="Close drawer">
                &times;
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-6">
              {drawerContent}
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};""",
    "src/components/motion/PageTransition.tsx": """import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';

export const PageTransition = ({ children }: { children: React.ReactNode }) => {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.div
      initial={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: 12 }}
      transition={{ duration: 0.25, ease: 'easeOut' }}
    >
      {children}
    </motion.div>
  );
};""",
    "src/components/motion/SectionReveal.tsx": """import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';

export const SectionReveal = ({ children, className = '' }: { children: React.ReactNode, className?: string }) => {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.section
      initial={shouldReduceMotion ? { opacity: 1 } : { opacity: 0, y: 20 }}
      whileInView={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-50px' }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className={className}
    >
      {children}
    </motion.section>
  );
};""",
    "src/components/motion/FadeIn.tsx": """import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';

export const FadeIn = ({ children, delay = 0 }: { children: React.ReactNode, delay?: number }) => {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3, delay: shouldReduceMotion ? 0 : delay }}
    >
      {children}
    </motion.div>
  );
};""",
    "src/components/motion/MotionConfig.tsx": """import React from 'react';
import { MotionConfig as FramerMotionConfig } from 'framer-motion';

export const MotionConfig = ({ children }: { children: React.ReactNode }) => {
  return (
    <FramerMotionConfig reducedMotion="user">
      {children}
    </FramerMotionConfig>
  );
};""",
    "src/components/shell/NavRail.tsx": """import React from 'react';
import { useTranslations } from 'next-intl';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { motion } from 'framer-motion';

export const NavRail = () => {
  const t = useTranslations('nav');
  const pathname = usePathname();

  const links = [
    { href: '/', label: t('home'), icon: 'H' },
    { href: '/assessment', label: t('assessment'), icon: 'A' },
    { href: '/practitioner/login', label: t('practitioners'), icon: 'P' },
  ];

  return (
    <nav className="hidden md:flex flex-col w-[72px] hover:w-[220px] transition-all duration-300 ease-in-out fixed inset-y-0 left-0 bg-pb-900 border-r border-border-subtle z-40 group overflow-hidden">
      <div className="flex items-center justify-center h-16 shrink-0 group-hover:justify-start group-hover:px-6">
        <svg className="w-8 h-8 text-pb-500 shrink-0" viewBox="0 0 100 100" fill="currentColor">
          <rect width="100" height="100" rx="20" fill="#1C3FAA" />
          <path d="M 30 30 L 70 30 L 70 45 L 45 45 L 45 55 L 65 55 L 65 70 L 30 70 Z" fill="#16A97C" />
        </svg>
        <span className="ml-3 font-bold text-lg text-white opacity-0 group-hover:opacity-100 whitespace-nowrap transition-opacity duration-300">
          Eucrasia
        </span>
      </div>
      
      <div className="flex-1 py-8 flex flex-col gap-2">
        {links.map((link) => {
          // Simplistic active check for this phase
          const isActive = pathname === link.href || (pathname.startsWith('/en' + link.href) && link.href !== '/');
          return (
            <Link key={link.href} href={link.href} className={`flex items-center px-6 py-3 relative transition-colors ${isActive ? 'text-white' : 'text-text-secondary hover:text-white hover:bg-surface-1'}`}>
              {isActive && (
                <motion.div layoutId="navIndicator" className="absolute left-0 top-0 bottom-0 w-1 bg-ga-500 rounded-r" />
              )}
              <span className="w-6 h-6 flex items-center justify-center font-bold text-sm shrink-0">
                {link.icon}
              </span>
              <span className="ml-4 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                {link.label}
              </span>
            </Link>
          );
        })}
      </div>
      
      <div className="p-4 group-hover:px-6 mb-4">
        <button className="flex items-center text-text-muted hover:text-white w-full">
          <span className="w-6 h-6 shrink-0 flex items-center justify-center">L</span>
          <span className="ml-4 whitespace-nowrap opacity-0 group-hover:opacity-100 text-sm">{t('language_switch')}</span>
        </button>
      </div>
    </nav>
  );
};""",
    "src/components/shell/TopBar.tsx": """import React from 'react';
import { useUIStore } from '@/stores/uiStore';
import { useTranslations } from 'next-intl';

export const TopBar = () => {
  const { openDrawer } = useUIStore();
  const t = useTranslations('nav');

  return (
    <header className="md:hidden fixed top-0 inset-x-0 h-16 bg-pb-900 border-b border-border-subtle z-40 flex items-center justify-between px-4">
      <button className="text-text-muted p-2" aria-label={t('language_switch')}>
        L
      </button>
      <div className="font-bold text-lg text-white flex items-center">
        <svg className="w-6 h-6 mr-2" viewBox="0 0 100 100" fill="currentColor">
          <rect width="100" height="100" rx="20" fill="#1C3FAA" />
          <path d="M 30 30 L 70 30 L 70 45 L 45 45 L 45 55 L 65 55 L 65 70 L 30 70 Z" fill="#16A97C" />
        </svg>
        Eucrasia
      </div>
      <button 
        onClick={() => openDrawer(<div className="p-4">Menu Content</div>)}
        className="text-white p-2"
        aria-label={t('open_menu')}
      >
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
    </header>
  );
};""",
    "src/components/shell/MobileNav.tsx": """import React from 'react';
import Link from 'next/link';
import { useTranslations } from 'next-intl';
import { usePathname } from 'next/navigation';

export const MobileNav = () => {
  const t = useTranslations('nav');
  const pathname = usePathname();

  const links = [
    { href: '/', label: t('home'), icon: 'H' },
    { href: '/assessment', label: t('assessment'), icon: 'A' },
    { href: '/practitioner/login', label: t('practitioners'), icon: 'P' },
  ];

  return (
    <nav className="md:hidden fixed bottom-0 inset-x-0 bg-pb-900 border-t border-border-subtle z-40 pb-safe">
      <div className="flex items-center justify-around h-16">
        {links.map((link) => {
          const isActive = pathname === link.href || (pathname.startsWith('/en' + link.href) && link.href !== '/');
          return (
            <Link key={link.href} href={link.href} className={`flex flex-col items-center justify-center w-full h-full ${isActive ? 'text-ga-500' : 'text-text-secondary'}`}>
              <span className="font-bold text-sm mb-1">{link.icon}</span>
              <span className="text-[10px]">{link.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
};""",
    "src/components/shell/Footer.tsx": """import React from 'react';
import { useTranslations } from 'next-intl';

export const Footer = () => {
  const t = useTranslations('footer');

  return (
    <footer className="w-full border-t border-border-subtle py-8 mt-auto px-6 md:px-12">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center text-text-muted text-sm">
        <p>{t('tagline')}</p>
        <p className="mt-2 md:mt-0">{t('copyright')}</p>
      </div>
    </footer>
  );
};""",
    "src/components/shell/AppShell.tsx": """import React from 'react';
import { NavRail } from './NavRail';
import { TopBar } from './TopBar';
import { MobileNav } from './MobileNav';
import { Footer } from './Footer';
import { PageTransition } from '../motion/PageTransition';
import { ToastContainer } from '../ui/Toast';
import { Modal } from '../ui/Modal';
import { Drawer } from '../ui/Drawer';
import { useTranslations } from 'next-intl';

export const AppShell = ({ children }: { children: React.ReactNode }) => {
  const t = useTranslations('a11y');

  return (
    <div className="min-h-screen bg-pb-900 text-text-primary flex flex-col font-sans">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:p-4 focus:bg-pb-800 focus:z-50 focus:text-white">
        {t('skip_to_main')}
      </a>
      
      <TopBar />
      <NavRail />
      
      <div className="flex-1 flex flex-col md:pl-[72px] pt-16 md:pt-0 pb-16 md:pb-0 transition-all duration-300">
        <main id="main-content" className="flex-1 flex flex-col relative w-full">
          {children}
        </main>
        <Footer />
      </div>
      
      <MobileNav />
      <ToastContainer />
      <Modal />
      <Drawer />
    </div>
  );
};"""
}

for rel_path, content in files.items():
    abs_path = os.path.join(base_dir, rel_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Batch 3 created.")
