import type { ReactNode } from "react";

const Svg = ({ children, size = 20, stroke = 2.2 }: { children: ReactNode; size?: number; stroke?: number }) => (
  <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round">
    {children}
  </svg>
);

export const BackIcon = () => <Svg><path d="M15 18l-6-6 6-6" /></Svg>;
export const SyncIcon = () => <Svg stroke={2.4}><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7" /></Svg>;
export const MoreIcon = () => (
  <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
    <circle cx="5" cy="12" r="1.8" /><circle cx="12" cy="12" r="1.8" /><circle cx="19" cy="12" r="1.8" />
  </svg>
);
export const CheckIcon = () => <Svg size={16} stroke={3}><path d="M5 12l5 5 9-10" /></Svg>;
export const ChevronIcon = () => <Svg size={18}><path d="M6 9l6 6 6-6" /></Svg>;
export const PlusIcon = () => <Svg><path d="M12 5v14M5 12h14" /></Svg>;
export const CloseIcon = () => <Svg><path d="M6 6l12 12M18 6L6 18" /></Svg>;
export const ExternalIcon = () => <Svg size={18}><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /></Svg>;
export const CalendarIcon = () => <Svg size={18}><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></Svg>;
