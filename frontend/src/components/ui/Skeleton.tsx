import React from 'react';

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
};
