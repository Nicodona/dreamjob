import * as Speech from 'expo-speech';
import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { AskBox } from '../learning';
import { Button, Card, ErrorBox, errorText, Header, Loading, Note, Row, Screen, Split, T, Tag, useLoad } from '../components';
import { colors } from '../theme';

const say = (text) => {
  try { Speech.stop(); Speech.speak(text, { language: 'fr-FR', rate: 0.85 }); } catch { /* no voice on this device */ }
};

export default function LessonScreen({ navigation, route }) {
  const { number } = route.params;
  const { data, error, reload } = useLoad(() => api.lesson(number), [number]);
  const [hidden, setHidden] = useState(false);
  const [picked, setPicked] = useState({});
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const lesson = data?.lesson;
  useEffect(() => { setPicked({}); setResult(null); setHidden(false); }, [number]);
  useEffect(() => () => { try { Speech.stop(); } catch { /* nothing to stop */ } }, []);
  const back = () => (navigation.canGoBack() ? navigation.goBack() : navigation.navigate('Main', { screen: 'Learn' }));

  if (!lesson) return <View style={{ flex: 1 }}><Header title="French" onBack={back} /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const check = async () => {
    setBusy(true); setProblem('');
    try { setResult(await api.quiz(number, lesson.quiz.map((_, i) => picked[i] ?? -1))); } catch (e) { setProblem(errorText(e)); }
    setBusy(false);
  };
  const all = lesson.quiz.every((_, i) => picked[i] != null);

  const phrases = (
    <>
    <Card title="Six phrases" right={<Button title={hidden ? 'Show the English' : 'Hide the English'} small tone="line" onPress={() => setHidden(!hidden)} />}>
      <T.small>Tap a phrase to hear it. Say it aloud twice, then hide the English and test yourself.</T.small>
      {lesson.phrases.map((p) => (
        <Pressable key={p.fr} onPress={() => say(p.fr)} accessibilityRole="button" accessibilityLabel={`Hear: ${p.fr}`}
          style={({ hovered, pressed }) => [s.phrase, (hovered || pressed) && { backgroundColor: colors.blueSoft }]}>
          <View style={s.play}><Text style={s.playText}>▶</Text></View>
          <View style={{ flex: 1 }}>
            <Text style={s.fr}>{p.fr}</Text>
            {hidden ? null : <Text style={s.en}>{p.en}</Text>}
            {p.say && !hidden ? <Text style={s.say}>Say: {p.say}</Text> : null}
          </View>
        </Pressable>
      ))}
    </Card>
    <AskBox ai={data.ai} about="this French lesson" ask={(q) => api.lessonAsk(number, q)} />
    </>
  );

  const quiz = (
    <>
      <Card title="The rule" tone="gold"><T.p>{lesson.rule}</T.p></Card>
      <Card title="Quick check" right={<Tag label="2 of 3 to pass" tone="plain" />}>
        {lesson.quiz.map((item, index) => (
          <View key={item.q} style={{ gap: 6, marginBottom: 8 }}>
            <Text style={s.q}>{index + 1}. {item.q}</Text>
            {item.options.map((option, choice) => {
              const on = picked[index] === choice;
              const right = result && result.result.correct[index] === choice;
              const wrong = result && on && !right;
              return (
                <Pressable key={option} disabled={!!result} onPress={() => setPicked({ ...picked, [index]: choice })}
                  accessibilityRole="radio" accessibilityState={{ selected: on }} accessibilityLabel={option}
                  style={[s.option, on && s.optionOn, right && s.optionRight, wrong && s.optionWrong]}>
                  <Text style={[s.optionText, (on || right) && { fontWeight: '700' }]}>{option}</Text>
                </Pressable>
              );
            })}
          </View>
        ))}
        <ErrorBox text={problem} />
        {!result ? <Button title="Check my answers" tone="gold" onPress={check} busy={busy} disabled={!all} /> : null}
        {result ? (
          <>
            <Note tone={result.result.passed ? 'green' : 'red'}
              text={result.result.passed ? `${result.result.right} of ${result.result.of}. Lesson passed. Bien joué !` : `${result.result.right} of ${result.result.of}. Read the phrases once more and try again.`} />
            <Row wrap>
              {result.result.passed && result.next ? <Button title={`Next: lesson ${result.next}`} tone="gold" onPress={() => navigation.replace('Lesson', { number: result.next })} /> : null}
              {!result.result.passed ? <Button title="Try again" tone="gold" onPress={() => { setPicked({}); setResult(null); }} /> : null}
              <Button title="All lessons" tone="line" onPress={() => navigation.navigate('Main', { screen: 'Learn' })} />
            </Row>
          </>
        ) : null}
      </Card>
    </>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title={lesson.title} small={`French lesson ${lesson.number}  ·  ${lesson.level}`} onBack={back} />
      <Screen>
        <T.muted>{lesson.goal}</T.muted>
        <Split main={phrases} side={quiz} />
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  phrase: { flexDirection: 'row', gap: 12, alignItems: 'center', paddingVertical: 10, paddingHorizontal: 8, borderRadius: 12, borderTopWidth: 1, borderTopColor: colors.line },
  play: { width: 34, height: 34, borderRadius: 17, backgroundColor: colors.navy, alignItems: 'center', justifyContent: 'center' },
  playText: { color: colors.gold, fontSize: 12, marginLeft: 2 },
  fr: { fontSize: 17, fontWeight: '700', color: colors.ink, lineHeight: 23 },
  en: { fontSize: 14, color: colors.muted, marginTop: 1 },
  say: { fontSize: 12.5, color: colors.blue, marginTop: 2, fontStyle: 'italic' },
  q: { fontSize: 15, fontWeight: '700', color: colors.ink },
  option: { borderWidth: 1.5, borderColor: colors.line, borderRadius: 10, paddingVertical: 10, paddingHorizontal: 12, backgroundColor: colors.card },
  optionOn: { borderColor: colors.navy, backgroundColor: colors.navySoft },
  optionRight: { borderColor: colors.green, backgroundColor: colors.greenSoft },
  optionWrong: { borderColor: colors.red, backgroundColor: colors.redSoft },
  optionText: { fontSize: 14.5, color: colors.ink },
});
