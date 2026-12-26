"use client";
import React from 'react';
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion';
import { useToastStore } from '@/stores/toastStore';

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
            exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, x: 50, transition: { duration: 0.06 } }}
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
};
