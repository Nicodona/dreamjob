import { Platform } from 'react-native';

export const colors = {
  bg: '#F3F6FB',
  card: '#FFFFFF',
  ink: '#0F1B2D',
  muted: '#5B6B80',
  faint: '#9AA8BA',
  line: '#DFE6EF',
  navy: '#0B1F3A',
  navyDeep: '#071628',
  navySoft: '#E6ECF5',
  navyText: '#B9C8DD',
  gold: '#F5A524',
  goldSoft: '#FDF1D7',
  onGold: '#241700',
  amber: '#8A5A00',
  green: '#12805C',
  greenSoft: '#DEF3EA',
  blue: '#1E63B5',
  blueSoft: '#E1EEFB',
  purple: '#6B3FA0',
  purpleSoft: '#EEE6F8',
  red: '#B3261E',
  redSoft: '#FBE4E2',
  white: '#FFFFFF',
};

export const space = { xs: 4, s: 8, m: 12, l: 16, xl: 24 };
export const radius = { s: 9, m: 12, l: 18, pill: 99 };
export const font = { small: 12.5, body: 14.5, title: 16.5, big: 21, huge: 30 };
export const shadow = Platform.select({
  web: { boxShadow: '0 1px 2px rgba(15,27,45,0.05), 0 6px 18px rgba(15,27,45,0.05)' },
  default: { elevation: 1 },
});
