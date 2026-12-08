import { useWindowDimensions } from 'react-native';

// One app for every screen size. The page reads the size of the window (and
// follows it when a browser window is resized or a tablet is turned):
// - a phone: the bottom tabs and the page as wide as the phone;
// - a tablet held upright: the same, with the page kept in the middle;
// - a computer or a tablet on its side: a menu on the left, a wider page,
//   and two columns on the pages that have room for them.
// A phone on its side stays a phone: it is wide but not tall enough for the menu.
export const SIDEBAR = 232;
const PAGE_WIDE = 1180;
const PAGE_COMPACT = 720;

export function layoutFor(width, height) {
  const wide = width >= 900 && height >= 500;
  const pad = wide ? 32 : 12;
  const page = wide ? PAGE_WIDE : PAGE_COMPACT;
  const content = Math.max(0, Math.min(page, width - (wide ? SIDEBAR : 0) - 2 * pad));
  return {
    wide,
    pad,
    page,
    content,
    // Two columns side by side (the post and its settings, a list and its details).
    split: wide && content >= 900,
    // Cards two by two.
    pairs: content >= 600,
    // The whole week at once on the Plan page.
    week: content >= 840,
  };
}

export function useLayout() {
  const { width, height } = useWindowDimensions();
  return layoutFor(width, height);
}
