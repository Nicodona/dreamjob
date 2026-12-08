import * as Clipboard from 'expo-clipboard';
import { Children, createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator, KeyboardAvoidingView, Linking, Platform, Pressable, RefreshControl, ScrollView, StyleSheet,
  Text, TextInput, View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Svg, { Circle } from 'react-native-svg';

import { useLayout } from './layout';
import { colors, font, radius, shadow, space } from './theme';

export const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

// Loads a page's data, and again on pull down or when the page is shown again.
export function useLoad(loader, deps = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; }, []);
  const load = useCallback(async () => {
    try {
      const result = await loader();
      if (alive.current) { setData(result); setError(''); }
    } catch (e) {
      if (alive.current) setError(errorText(e));
    }
  }, deps);
  useEffect(() => { load(); }, [load]);
  return { data, setData, error, reload: load };
}

export function errorText(error) {
  if (!error?.response) return 'No connection. Check your internet and try again.';
  return error.response.data?.message || error.response.data?.detail || 'Something went wrong. Please try again.';
}

export function openLink(url) {
  if (!url) return;
  if (Platform.OS === 'web') window.open(url, '_blank', 'noopener');
  else Linking.openURL(url).catch(() => {});
}

export function mailLink(to, subject, body) {
  return `mailto:${encodeURIComponent(to || '')}?subject=${encodeURIComponent(subject || '')}&body=${encodeURIComponent(body || '')}`;
}

// On a phone a navy bar at the top. On a computer the title sits on the page.
export function Header({ small, title, right, onBack }) {
  const insets = useSafeAreaInsets();
  const { wide, page } = useLayout();
  return (
    <View style={wide ? styles.headerWide : [styles.header, { paddingTop: insets.top + space.m }]}>
      <View style={[styles.pageBox, { maxWidth: page }]}>
        {onBack ? (
          <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" hitSlop={10} style={styles.back}>
            <Text style={[styles.backText, wide && styles.backTextWide]}>{'‹ Back'}</Text>
          </Pressable>
        ) : null}
        <View style={styles.rowBetween}>
          <View style={styles.flex}>
            {small ? <Text style={wide ? styles.headerSmallWide : styles.headerSmall}>{small}</Text> : null}
            <Text style={wide ? styles.headerTitleWide : styles.headerTitle} numberOfLines={2}>{title}</Text>
          </View>
          {right}
        </View>
      </View>
    </View>
  );
}

export function Screen({ children, onRefresh, footer, narrow }) {
  const [busy, setBusy] = useState(false);
  const { wide } = useLayout();
  const refresh = useCallback(async () => {
    setBusy(true);
    try { await onRefresh(); } finally { setBusy(false); }
  }, [onRefresh]);
  return (
    <KeyboardFrame>
      <ScrollView
        style={styles.flex}
        contentContainerStyle={wide ? styles.pageWide : styles.page}
        keyboardShouldPersistTaps="handled"
        refreshControl={onRefresh ? <RefreshControl refreshing={busy} onRefresh={refresh} tintColor={colors.navy} /> : undefined}
      >
        <PageBox narrow={narrow} style={wide ? styles.gapWide : styles.gap}>{children}</PageBox>
      </ScrollView>
      {footer}
    </KeyboardFrame>
  );
}

export function PageBox({ narrow, style, children }) {
  const { wide, page } = useLayout();
  return (
    <View style={[styles.pageBox, { maxWidth: page }]}>
      <View style={[narrow && wide && styles.narrow, style]}>{children}</View>
    </View>
  );
}

// Two columns on a computer, one under the other anywhere smaller.
export function Split({ main, side }) {
  const { split, wide } = useLayout();
  const gap = wide ? styles.gapWide : styles.gap;
  return (
    <View style={split ? styles.splitRow : gap}>
      <View style={[split && styles.splitMain, gap]}>{main}</View>
      <View style={[split && styles.splitSide, gap]}>{side}</View>
    </View>
  );
}

// Cards two or three across when there is room, one per row on a phone.
export function Grid({ children, three }) {
  const { pairs, split, wide } = useLayout();
  const items = Children.toArray(children);
  if (!pairs) return <View style={wide ? styles.gapWide : styles.gap}>{items}</View>;
  const width = three && split ? '32%' : '48.8%';
  return (
    <View style={[styles.grid, wide ? styles.gapWide : styles.gap]}>
      {items.map((item) => <View key={item.key} style={{ width, flexGrow: 1, maxWidth: three && split ? '33%' : '50%' }}>{item}</View>)}
    </View>
  );
}

export function KeyboardFrame({ children, style }) {
  if (Platform.OS === 'web') return <View style={[styles.flex, style]}>{children}</View>;
  return <KeyboardAvoidingView style={[styles.flex, style]} behavior="padding">{children}</KeyboardAvoidingView>;
}

export function Card({ title, right, children, style, tone, onPress, label }) {
  const body = (
    <>
      {title || right ? (
        <View style={styles.rowBetween}>
          <Text style={[styles.cardTitle, tone === 'navy' && { color: colors.white }]}>{title}</Text>
          {typeof right === 'string' ? <Text style={styles.muted}>{right}</Text> : right}
        </View>
      ) : null}
      {children}
    </>
  );
  const look = [styles.card, tone === 'navy' && styles.cardNavy, tone === 'gold' && styles.cardGold, style];
  if (!onPress) return <View style={look}>{body}</View>;
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={label}
      style={({ pressed, hovered }) => [...look, (pressed || hovered) && styles.cardHover]}>
      {body}
    </Pressable>
  );
}

export function Row({ children, style, wrap }) {
  return <View style={[styles.row, wrap && { flexWrap: 'wrap' }, style]}>{children}</View>;
}

const TAGS = {
  navy: [colors.navySoft, colors.navy], green: [colors.greenSoft, colors.green], gold: [colors.goldSoft, colors.amber],
  red: [colors.redSoft, colors.red], blue: [colors.blueSoft, colors.blue], plain: [colors.bg, colors.muted],
  purple: [colors.purpleSoft, colors.purple],
};

export function Tag({ label, tone = 'navy' }) {
  const [bg, fg] = TAGS[tone] || TAGS.navy;
  return <View style={[styles.tag, { backgroundColor: bg }]}><Text style={[styles.tagText, { color: fg }]}>{label}</Text></View>;
}

export const TRACK_TONE = { fit: 'green', stretch: 'blue', high_pay: 'gold', travel: 'purple', ai_training: 'navy' };
export const STAGE_TONE = {
  to_apply: 'plain', preparing: 'blue', applied: 'navy', assessment: 'gold', interview: 'purple', offer: 'green',
  rejected: 'red', no_reply: 'plain', withdrawn: 'plain',
};
export const REGION = {
  yes: ['Cameroon can apply', 'green'], maybe: ['Check if Cameroon can apply', 'gold'], no: ['Not open to Cameroon', 'red'],
};

export function Button({ title, onPress, tone = 'navy', busy, disabled, small, style, icon }) {
  const off = disabled || busy;
  const look = {
    navy: [styles.btnNavy, styles.btnTextLight], gold: [styles.btnGold, styles.btnTextGold],
    line: [styles.btnLine, styles.btnTextNavy], soft: [styles.btnSoft, styles.btnTextNavy],
    red: [styles.btnRed, styles.btnTextRed], green: [styles.btnGreen, styles.btnTextLight],
  }[tone];
  return (
    <Pressable onPress={off ? undefined : onPress} accessibilityRole="button" accessibilityLabel={title}
      accessibilityState={{ disabled: !!off }}
      style={({ pressed, hovered }) => [styles.btn, small && styles.btnSmall, look[0], off && styles.btnOff, (pressed || hovered) && !off && styles.btnHover, style]}>
      {busy ? <ActivityIndicator color={tone === 'navy' || tone === 'green' ? colors.white : colors.navy} />
        : <Text style={[styles.btnText, small && styles.btnTextSmall, look[1]]}>{icon ? `${icon}  ` : ''}{title}</Text>}
    </Pressable>
  );
}

// Copies text and says so for a moment.
export function CopyButton({ text, label = 'Copy', small = true, tone = 'soft' }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    await Clipboard.setStringAsync(text || '');
    setDone(true);
    setTimeout(() => setDone(false), 1600);
  };
  return <Button title={done ? 'Copied' : label} onPress={copy} small={small} tone={done ? 'green' : tone} />;
}

export function Field({ label, hint, style, multiline, ...props }) {
  return (
    <View style={styles.field}>
      {label ? <Text style={styles.label}>{label}</Text> : null}
      <TextInput
        placeholderTextColor={colors.faint}
        multiline={multiline}
        textAlignVertical={multiline ? 'top' : 'center'}
        accessibilityLabel={label || props.placeholder}
        style={[styles.input, multiline && styles.inputMulti, style]}
        {...props}
      />
      {hint ? <Text style={styles.hint}>{hint}</Text> : null}
    </View>
  );
}

export function Chips({ options, value, onChange }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
      {options.map((o) => {
        const on = o.key === value;
        return (
          <Pressable key={String(o.key)} onPress={() => onChange(o.key)} accessibilityRole="button"
            accessibilityState={{ selected: on }} accessibilityLabel={o.label}
            style={[styles.chip, on && styles.chipOn]}>
            <Text style={[styles.chipText, on && styles.chipTextOn]}>{o.label}{o.count != null ? `  ${o.count}` : ''}</Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

export function Bar({ value, of, tone = colors.gold, track = colors.line, height = 8 }) {
  const part = of > 0 ? Math.max(0, Math.min(1, value / of)) : 0;
  return (
    <View style={{ height, borderRadius: height, backgroundColor: track, overflow: 'hidden' }}>
      <View style={{ width: `${part * 100}%`, height, borderRadius: height, backgroundColor: tone }} />
    </View>
  );
}

// A ring that fills as the goal is reached, with the count in the middle.
export function Ring({ value, of, size = 92, stroke = 9, color = colors.gold, track = 'rgba(255,255,255,0.16)', textColor = colors.white, label }) {
  const r = (size - stroke) / 2;
  const around = 2 * Math.PI * r;
  const part = of > 0 ? Math.max(0, Math.min(1, value / of)) : 0;
  return (
    <View style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
      <Svg width={size} height={size} style={{ position: 'absolute', transform: [{ rotate: '-90deg' }] }}>
        <Circle cx={size / 2} cy={size / 2} r={r} stroke={track} strokeWidth={stroke} fill="none" />
        <Circle cx={size / 2} cy={size / 2} r={r} stroke={color} strokeWidth={stroke} fill="none"
          strokeDasharray={`${around * part} ${around}`} strokeLinecap="round" />
      </Svg>
      <Text style={{ color: textColor, fontSize: size * 0.26, fontWeight: '800' }}>{value}<Text style={{ fontSize: size * 0.15, fontWeight: '600' }}>/{of}</Text></Text>
      {label ? <Text style={{ color: textColor, opacity: 0.8, fontSize: 10, marginTop: -2 }}>{label}</Text> : null}
    </View>
  );
}

export function Score({ value }) {
  const tone = value >= 70 ? colors.green : value >= 50 ? colors.amber : colors.muted;
  return (
    <View style={[styles.score, { borderColor: tone }]} accessibilityLabel={`Match ${value} out of 100`}>
      <Text style={[styles.scoreText, { color: tone }]}>{value}</Text>
    </View>
  );
}

export function Check({ done, text, onPress }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="checkbox" accessibilityState={{ checked: !!done }} accessibilityLabel={text} style={styles.check}>
      <View style={[styles.box, done && styles.boxOn]}>{done ? <Text style={styles.tick}>✓</Text> : null}</View>
      <Text style={[styles.checkText, done && styles.checkDone]}>{text}</Text>
    </Pressable>
  );
}

export function Note({ text, tone = 'gold' }) {
  const [bg, fg] = TAGS[tone] || TAGS.gold;
  return <View style={[styles.note, { backgroundColor: bg }]}><Text style={[styles.noteText, { color: fg }]}>{text}</Text></View>;
}

export function Loading() {
  return <View style={styles.center}><ActivityIndicator size="large" color={colors.navy} /></View>;
}

export function Empty({ title, text, action }) {
  return (
    <View style={styles.empty}>
      <Text style={styles.emptyTitle}>{title}</Text>
      {text ? <Text style={styles.emptyText}>{text}</Text> : null}
      {action}
    </View>
  );
}

export function ErrorBox({ text, onRetry }) {
  if (!text) return null;
  return (
    <View style={[styles.note, { backgroundColor: colors.redSoft }]}>
      <Text style={[styles.noteText, { color: colors.red }]}>{text}</Text>
      {onRetry ? <Button title="Try again" small tone="line" onPress={onRetry} style={{ marginTop: 8, alignSelf: 'flex-start' }} /> : null}
    </View>
  );
}

export const T = {
  h: (props) => <Text {...props} style={[styles.h, props.style]} />,
  p: (props) => <Text {...props} style={[styles.p, props.style]} />,
  muted: (props) => <Text {...props} style={[styles.muted, props.style]} />,
  small: (props) => <Text {...props} style={[styles.small, props.style]} />,
  label: (props) => <Text {...props} style={[styles.sectionLabel, props.style]} />,
};

export function niceDate(value, withYear) {
  if (!value) return '';
  const d = new Date(typeof value === 'string' && value.length === 10 ? `${value}T12:00:00` : value);
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  return `${days[d.getDay()]} ${d.getDate()} ${months[d.getMonth()]}${withYear ? ` ${d.getFullYear()}` : ''}`;
}

export function daysFrom(value) {
  if (!value) return null;
  const d = new Date(typeof value === 'string' && value.length === 10 ? `${value}T12:00:00` : value);
  const today = new Date(); today.setHours(12, 0, 0, 0);
  return Math.round((d - today) / 86400000);
}

const styles = StyleSheet.create({
  flex: { flex: 1, minWidth: 0 },
  header: { backgroundColor: colors.navy, paddingHorizontal: space.l, paddingBottom: space.l },
  headerWide: { paddingHorizontal: 32, paddingTop: 30, paddingBottom: 4 },
  headerSmall: { color: colors.navyText, fontSize: font.small, marginBottom: 2 },
  headerSmallWide: { color: colors.muted, fontSize: font.body, marginBottom: 2 },
  headerTitle: { color: colors.white, fontSize: font.big, fontWeight: '800' },
  headerTitleWide: { color: colors.ink, fontSize: 30, fontWeight: '800' },
  back: { marginBottom: space.s, alignSelf: 'flex-start' },
  backText: { color: colors.navyText, fontSize: font.body, fontWeight: '600' },
  backTextWide: { color: colors.blue },
  pageBox: { width: '100%', alignSelf: 'center' },
  page: { padding: space.m, paddingBottom: 40 },
  pageWide: { paddingHorizontal: 32, paddingTop: 16, paddingBottom: 48 },
  gap: { gap: space.m },
  gapWide: { gap: 20 },
  narrow: { maxWidth: 720 },
  splitRow: { flexDirection: 'row', gap: 20, alignItems: 'flex-start' },
  splitMain: { flex: 3, minWidth: 0 },
  splitSide: { flex: 2, minWidth: 0 },
  grid: { flexDirection: 'row', flexWrap: 'wrap' },
  card: { backgroundColor: colors.card, borderRadius: radius.l, padding: space.l, gap: space.s, borderWidth: 1, borderColor: colors.line, ...shadow },
  cardNavy: { backgroundColor: colors.navy, borderColor: colors.navy },
  cardGold: { backgroundColor: colors.goldSoft, borderColor: '#F3D9A0' },
  cardHover: { borderColor: colors.blue },
  cardTitle: { fontSize: font.title, fontWeight: '700', color: colors.ink, flex: 1 },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.s },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: space.s },
  muted: { color: colors.muted, fontSize: font.body, lineHeight: 20 },
  small: { color: colors.muted, fontSize: font.small, lineHeight: 17 },
  h: { color: colors.ink, fontSize: font.title, fontWeight: '700' },
  p: { color: colors.ink, fontSize: font.body, lineHeight: 21 },
  sectionLabel: { color: colors.muted, fontSize: 11, fontWeight: '700', letterSpacing: 1, textTransform: 'uppercase' },
  tag: { paddingHorizontal: 9, paddingVertical: 4, borderRadius: radius.pill, alignSelf: 'flex-start' },
  tagText: { fontSize: 11.5, fontWeight: '700' },
  btn: { minHeight: 46, borderRadius: radius.m, paddingHorizontal: space.l, alignItems: 'center', justifyContent: 'center' },
  btnSmall: { minHeight: 34, paddingHorizontal: space.m, borderRadius: radius.s },
  btnNavy: { backgroundColor: colors.navy },
  btnGold: { backgroundColor: colors.gold },
  btnGreen: { backgroundColor: colors.green },
  btnLine: { backgroundColor: colors.card, borderWidth: 1, borderColor: colors.line },
  btnSoft: { backgroundColor: colors.navySoft },
  btnRed: { backgroundColor: colors.redSoft },
  btnOff: { opacity: 0.45 },
  btnHover: { opacity: 0.86 },
  btnText: { fontSize: font.body, fontWeight: '700' },
  btnTextSmall: { fontSize: font.small },
  btnTextLight: { color: colors.white },
  btnTextGold: { color: colors.onGold },
  btnTextNavy: { color: colors.navy },
  btnTextRed: { color: colors.red },
  field: { gap: 5 },
  label: { color: colors.ink, fontSize: font.small, fontWeight: '700' },
  hint: { color: colors.muted, fontSize: font.small },
  input: { backgroundColor: colors.card, borderWidth: 1, borderColor: colors.line, borderRadius: radius.m, paddingHorizontal: space.m, paddingVertical: 10, fontSize: 16, color: colors.ink, minHeight: 46 },
  inputMulti: { minHeight: 120, paddingTop: 12, lineHeight: 22 },
  chips: { gap: space.s, paddingVertical: 2 },
  chip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: radius.pill, backgroundColor: colors.card, borderWidth: 1, borderColor: colors.line },
  chipOn: { backgroundColor: colors.navy, borderColor: colors.navy },
  chipText: { color: colors.ink, fontSize: font.small, fontWeight: '600' },
  chipTextOn: { color: colors.white },
  score: { width: 44, height: 44, borderRadius: 22, borderWidth: 3, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.card },
  scoreText: { fontSize: 15, fontWeight: '800' },
  check: { flexDirection: 'row', alignItems: 'flex-start', gap: space.m, paddingVertical: 7 },
  box: { width: 24, height: 24, borderRadius: 7, borderWidth: 2, borderColor: colors.faint, alignItems: 'center', justifyContent: 'center', marginTop: 1 },
  boxOn: { backgroundColor: colors.green, borderColor: colors.green },
  tick: { color: colors.white, fontWeight: '800', fontSize: 14 },
  checkText: { flex: 1, color: colors.ink, fontSize: font.body, lineHeight: 21 },
  checkDone: { color: colors.muted, textDecorationLine: 'line-through' },
  note: { borderRadius: radius.m, padding: space.m },
  noteText: { fontSize: font.small, lineHeight: 19, fontWeight: '600' },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 40 },
  empty: { alignItems: 'center', padding: 28, gap: space.s },
  emptyTitle: { fontSize: font.title, fontWeight: '700', color: colors.ink, textAlign: 'center' },
  emptyText: { color: colors.muted, fontSize: font.body, textAlign: 'center', lineHeight: 21, maxWidth: 420 },
});
