// Icons.tsx - Provides clean 16px monochrome inline SVG icons without external icon dependencies.
import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

function BaseIcon({ className = "h-4 w-4", children, ...props }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={`shrink-0 ${className}`}
      {...props}
    >
      {children}
    </svg>
  );
}

export const IconHome = (p: IconProps) => <BaseIcon {...p}><path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5" /></BaseIcon>;
export const IconCheckSquare = (p: IconProps) => <BaseIcon {...p}><rect x="3" y="3" width="18" height="18" rx="3" /><path d="m9 12 2 2 4-4" /></BaseIcon>;
export const IconBox = (p: IconProps) => <BaseIcon {...p}><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z" /><path d="m3.3 7 8.7 5 8.7-5M12 22V12" /></BaseIcon>;
export const IconShoppingCart = (p: IconProps) => <BaseIcon {...p}><circle cx="9" cy="20" r="1.5" /><circle cx="18" cy="20" r="1.5" /><path d="M2.5 3.5H5l2.4 11a2 2 0 0 0 2 1.5h8.2a2 2 0 0 0 2-1.5L21 7H6" /></BaseIcon>;
export const IconFileText = (p: IconProps) => <BaseIcon {...p}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" /><path d="M14 2v6h6M8 13h8M8 17h6" /></BaseIcon>;
export const IconTruck = (p: IconProps) => <BaseIcon {...p}><path d="M1 4h13v12H1zM14 8h4l4 4v4h-8z" /><circle cx="5.5" cy="18.5" r="2.5" /><circle cx="18.5" cy="18.5" r="2.5" /></BaseIcon>;
export const IconClipboard = (p: IconProps) => <BaseIcon {...p}><rect x="8" y="2" width="8" height="4" rx="1" /><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" /></BaseIcon>;
export const IconPackageCheck = (p: IconProps) => <BaseIcon {...p}><path d="m16 16 2 2 4-4" /><path d="M21 10V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l2-1.14" /><path d="m3.3 7 8.7 5 8.7-5M12 22V12" /></BaseIcon>;
export const IconReceipt = (p: IconProps) => <BaseIcon {...p}><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z" /><path d="M8 8h8M8 12h8M8 16h5" /></BaseIcon>;
export const IconWallet = (p: IconProps) => <BaseIcon {...p}><path d="M20 7H5a2 2 0 0 1 0-4h14v4M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1V8a1 1 0 0 0-1-1Z" /><circle cx="17" cy="14" r="1" /></BaseIcon>;
export const IconBarChart = (p: IconProps) => <BaseIcon {...p}><path d="M3 3v18h18" /><path d="M7 16v-5M12 16V8M17 16v-3" /></BaseIcon>;
export const IconTag = (p: IconProps) => <BaseIcon {...p}><path d="M12 2H2v10l9.29 9.29a1 1 0 0 0 1.41 0l8.59-8.59a1 1 0 0 0 0-1.41Z" /><circle cx="7.5" cy="7.5" r="1" /></BaseIcon>;
export const IconUsers = (p: IconProps) => <BaseIcon {...p}><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></BaseIcon>;
export const IconBuilding = (p: IconProps) => <BaseIcon {...p}><rect x="4" y="2" width="16" height="20" rx="2" /><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M8 10h.01M16 10h.01M8 14h.01M16 14h.01" /></BaseIcon>;
export const IconLayers = (p: IconProps) => <BaseIcon {...p}><path d="m12 2 10 5-10 5L2 7Z" /><path d="m2 12 10 5 10-5M2 17l10 5 10-5" /></BaseIcon>;
export const IconWarehouse = (p: IconProps) => <BaseIcon {...p}><path d="M22 20V8l-10-5L2 8v12h20Z" /><path d="M6 20v-8h12v8M6 15h12" /></BaseIcon>;
export const IconRuler = (p: IconProps) => <BaseIcon {...p}><path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z" /><path d="m14.5 12.5 2-2M11.5 9.5l2-2M8.5 6.5l2-2" /></BaseIcon>;
export const IconUpload = (p: IconProps) => <BaseIcon {...p}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><path d="m17 8-5-5-5 5M12 3v12" /></BaseIcon>;
export const IconShield = (p: IconProps) => <BaseIcon {...p}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z" /></BaseIcon>;
export const IconSliders = (p: IconProps) => <BaseIcon {...p}><path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6" /></BaseIcon>;
export const IconBell = (p: IconProps) => <BaseIcon {...p}><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" /><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" /></BaseIcon>;
export const IconSearch = (p: IconProps) => <BaseIcon {...p}><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></BaseIcon>;
export const IconChevronDown = (p: IconProps) => <BaseIcon {...p}><path d="m6 9 6 6 6-6" /></BaseIcon>;
export const IconChevronLeft = (p: IconProps) => <BaseIcon {...p}><path d="m15 18-6-6 6-6" /></BaseIcon>;
export const IconChevronRight = (p: IconProps) => <BaseIcon {...p}><path d="m9 18 6-6-6-6" /></BaseIcon>;
export const IconMenu = (p: IconProps) => <BaseIcon {...p}><path d="M3 6h18M3 12h18M3 18h18" /></BaseIcon>;
export const IconX = (p: IconProps) => <BaseIcon {...p}><path d="M18 6 6 18M6 6l12 12" /></BaseIcon>;
export const IconPlus = (p: IconProps) => <BaseIcon {...p}><path d="M12 5v14M5 12h14" /></BaseIcon>;
export const IconRotateCcw = (p: IconProps) => <BaseIcon {...p}><path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><path d="M3 3v5h5" /></BaseIcon>;
export const IconLogOut = (p: IconProps) => <BaseIcon {...p}><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="m16 17 5-5-5-5M21 12H9" /></BaseIcon>;
export const IconUser = (p: IconProps) => <BaseIcon {...p}><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" /></BaseIcon>;
export const IconPanelLeft = (p: IconProps) => <BaseIcon {...p}><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M9 3v18" /></BaseIcon>;
export const IconAlertCircle = (p: IconProps) => <BaseIcon {...p}><circle cx="12" cy="12" r="10" /><path d="M12 8v4M12 16h.01" /></BaseIcon>;
export const IconCheckCircle = (p: IconProps) => <BaseIcon {...p}><circle cx="12" cy="12" r="10" /><path d="m9 12 2 2 4-4" /></BaseIcon>;
export const IconInfo = (p: IconProps) => <BaseIcon {...p}><circle cx="12" cy="12" r="10" /><path d="M12 16v-4M12 8h.01" /></BaseIcon>;
export const IconEye = (p: IconProps) => <BaseIcon {...p}><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z" /><circle cx="12" cy="12" r="3" /></BaseIcon>;
export const IconEyeOff = (p: IconProps) => <BaseIcon {...p}><path d="M9.88 9.88a3 3 0 1 0 4.24 4.24" /><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68" /><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61" /><path d="M2 2l20 20" /></BaseIcon>;
export const IconArrowRight = (p: IconProps) => <BaseIcon {...p}><path d="M5 12h14M13 6l6 6-6 6" /></BaseIcon>;
export const IconEdit = (p: IconProps) => <BaseIcon {...p}><path d="M12 20h9M16.5 3.5a2.12 2.12 0 1 1 3 3L7 19l-4 1 1-4Z" /></BaseIcon>;
export const IconLock = (p: IconProps) => <BaseIcon {...p}><rect x="3" y="11" width="18" height="11" rx="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" /></BaseIcon>;
