import React, { useEffect } from 'react';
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
};
