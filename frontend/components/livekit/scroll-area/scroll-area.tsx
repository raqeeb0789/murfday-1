'use client';

import { forwardRef, useCallback, useEffect, useRef } from 'react';
import { cn } from '@/lib/utils';

interface ScrollAreaProps {
  children?: React.ReactNode;
  className?: string;
}

export const ScrollArea = forwardRef<HTMLDivElement, ScrollAreaProps>(function ScrollArea(
  { className, children },
  ref
) {
  const scrollContentRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when content changes
  useEffect(() => {
    if (scrollContentRef.current) {
      const timer = setTimeout(() => {
        if (scrollContentRef.current) {
          scrollContentRef.current.scrollTop = scrollContentRef.current.scrollHeight;
        }
      }, 50);
      return () => clearTimeout(timer);
    }
  }, [children]);

  const mergedRef = useCallback(
    (node: HTMLDivElement | null) => {
      scrollContentRef.current = node;

      if (typeof ref === 'function') {
        ref(node);
      } else if (ref) {
        ref.current = node;
      }
    },
    [ref]
  );

  return (
    <div 
      ref={mergedRef} 
      className={cn('h-full w-full overflow-y-auto scroll-smooth bg-background', className)}
    >
      <div ref={contentRef} className="w-full">
        {children}
      </div>
    </div>
  );
});
