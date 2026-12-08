import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { api } from '../api';
import { Button, ErrorBox, errorText, Field, KeyboardFrame, useApp } from '../components';
import { useLayout } from '../layout';
import { colors } from '../theme';

const POINTS = [
  ['Every Tuesday', 'New jobs chosen for your resume: strong fits, high pay, work abroad and AI training.'],
  ['Ready to send', 'A resume, a cover letter and form answers written for each job.'],
  ['Ten minutes a day', 'One real interview question and one French lesson, with feedback.'],
];

export default function SignInScreen() {
  const { signIn } = useApp();
  const insets = useSafeAreaInsets();
  const { wide } = useLayout();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const submit = async () => {
    if (!email.trim() || !password) { setError('Type your email and your password.'); return; }
    setBusy(true); setError('');
    try {
      await signIn(await api.signIn(email.trim(), password));
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  };

  const pitch = (
    <View style={[s.pitch, wide && s.pitchWide, { paddingTop: insets.top + (wide ? 60 : 36) }]}>
      <Text style={s.brand}>Dream<Text style={{ color: colors.gold }}>Job</Text></Text>
      <Text style={s.line}>Your companion to the next job.</Text>
      {wide ? POINTS.map(([title, text]) => (
        <View key={title} style={s.point}>
          <View style={s.dot} />
          <View style={{ flex: 1 }}><Text style={s.pointTitle}>{title}</Text><Text style={s.pointText}>{text}</Text></View>
        </View>
      )) : null}
    </View>
  );

  return (
    <KeyboardFrame style={[s.page, wide && s.pageWide]}>
      {pitch}
      <View style={[s.formWrap, wide && s.formWrapWide]}>
        <View style={s.form}>
          <Text style={s.title}>Sign in</Text>
          <ErrorBox text={error} />
          <Field label="Email" value={email} onChangeText={setEmail} autoCapitalize="none" autoCorrect={false}
            keyboardType="email-address" autoComplete="email" placeholder="you@example.com" />
          <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry autoComplete="current-password"
            placeholder="Your password" onSubmitEditing={submit} />
          <Button title="Sign in" onPress={submit} busy={busy} tone="gold" />
        </View>
      </View>
    </KeyboardFrame>
  );
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.bg },
  pageWide: { flexDirection: 'row' },
  pitch: { backgroundColor: colors.navy, paddingHorizontal: 24, paddingBottom: 30 },
  pitchWide: { flex: 1, paddingHorizontal: 56, justifyContent: 'center', paddingBottom: 60 },
  brand: { color: colors.white, fontSize: 40, fontWeight: '800', letterSpacing: -1 },
  line: { color: colors.navyText, fontSize: 17, marginTop: 6, marginBottom: 8 },
  point: { flexDirection: 'row', gap: 14, marginTop: 22, maxWidth: 460 },
  dot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.gold, marginTop: 6 },
  pointTitle: { color: colors.white, fontSize: 17, fontWeight: '700' },
  pointText: { color: colors.navyText, fontSize: 15, lineHeight: 22, marginTop: 2 },
  formWrap: { flex: 1, padding: 20 },
  formWrapWide: { justifyContent: 'center', alignItems: 'center' },
  form: { width: '100%', maxWidth: 420, gap: 14, backgroundColor: colors.card, borderRadius: 18, padding: 22, borderWidth: 1, borderColor: colors.line },
  title: { fontSize: 22, fontWeight: '800', color: colors.ink },
});
