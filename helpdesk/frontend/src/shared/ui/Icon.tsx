import type { CSSProperties } from 'react';
import bell from './assets/bell.svg';
import headset from './assets/headset.svg';
import logout from './assets/logout.svg';
import message from './assets/message.svg';
import ticket from './assets/ticket.svg';
import ticketNav from './assets/ticket-nav.svg';

const assets = { bell, headset, logout, message, ticket, ticketNav };
const paths = {
  search: 'M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  plus: 'M12 5v14M5 12h14',
  refresh: 'M20 7v5h-5M4 17v-5h5M6 7a7 7 0 0 1 12-1l2 3M4 15l2 3a7 7 0 0 0 12-1',
  users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  chart: 'M4 3v18h17M9 16v-5M14 16V7M19 16v-8',
  settings: 'M4 7h16M4 17h16M8 4v6M16 14v6',
  clock: 'M12 8v4l3 2M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
  shield: 'M12 3 3 7v5c0 5 9 9 9 9s9-4 9-9V7l-9-4ZM8 12l3 3 5-6',
  layers: 'm12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 16l10 5 10-5',
  check: 'm5 12 4 4L19 6',
};
export type IconName = keyof typeof assets | keyof typeof paths;

export default function Icon({ name, size = 20, className = '' }: { name: IconName; size?: number; className?: string }) {
  const style = { '--icon-size': `${size}px` } as CSSProperties;
  if (name in assets) return <span aria-hidden="true" className={`ui-icon ${className}`} style={style}><img src={assets[name as keyof typeof assets]} alt="" /></span>;
  return <svg aria-hidden="true" className={`ui-icon ${className}`} style={style} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name as keyof typeof paths]} /></svg>;
}
