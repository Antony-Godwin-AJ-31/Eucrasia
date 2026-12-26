"use client";
import React from 'react';
import { MotionConfig as FramerMotionConfig } from 'framer-motion';

export const MotionConfig = ({ children }: { children: React.ReactNode }) => {
  return (
    <FramerMotionConfig reducedMotion="user">
      {children}
    </FramerMotionConfig>
  );
};
