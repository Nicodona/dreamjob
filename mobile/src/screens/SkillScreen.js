import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Button, Card, ErrorBox, errorText, Header, Loading, Note, Row, Screen, Split, T, Tag, useLoad } from '../components';
import { AskBox, CodeBlock } from '../learning';
import { colors } from '../theme';

// One lesson of the owner's stack: key points, one example, a three question check.
export default function SkillScreen({ navigation, route }) {
  const { track, number } = route.params;
  const { data, error, reload } = useLoad(() => api.skill(track, number), [track, number]);
  const [picked, setPicked] = useState({});
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const lesson = data?.lesson;
  useEffect(() => { setPicked({}); setResult(null); setProblem(''); }, [track, number]);
  const back = () => (navigation.canGoBack() ? navigation.goBack() : navigation.navigate('Main', { screen: 'Learn' }));

  if (!lesson) return <View style={{ flex: 1 }}><Header title="Your stack" onBack={back} /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const check = async () => {
    setBusy(true); setProblem('');
    try { setResult(await api.skillQuiz(track, number, lesson.quiz.map((_, i) => picked[i] ?? -1))); } catch (e) { setProblem(errorText(e)); }
    setBusy(false);
  };
  const all = lesson.quiz.every((_, i) => picked[i] != null);
  const next = result?.next;

  const main = (
    <>
      <Card title="What to know">
        {lesson.points.map((point, i) => (
          <Row key={point} style={{ alignItems: 'flex-start', gap: 10 }}>
            <View style={s.num}><Text style={s.numText}>{i + 1}</Text></View>
            <T.p style={{ flex: 1 }} selectable>{point}</T.p>
          </Row>
        ))}
      </Card>
      <Card title="Example">
        <CodeBlock code={lesson.example.code} lang={lesson.example.lang} />
        {lesson.example.note ? <T.p>{lesson.example.note}</T.p> : null}
      </Card>
      <AskBox ai={data.ai} about="this lesson" ask={(q) => api.skillAsk(track, number, q)} />
    </>
  );

  const side = (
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
          {result && result.result.why[index] ? <T.small style={s.why}>{result.result.why[index]}</T.small> : null}
        </View>
      ))}
      <ErrorBox text={problem} />
      {!result ? <Button title="Check my answers" tone="gold" onPress={check} busy={busy} disabled={!all} /> : null}
      {result ? (
        <>
          <Note tone={result.result.passed ? 'green' : 'red'}
            text={result.result.passed ? `${result.result.right} of ${result.result.of}. Lesson passed.` : `${result.result.right} of ${result.result.of}. Read the points once more and try again.`} />
          <Row wrap>
            {result.result.passed && next ? (
              <Button title={`Next: ${next.track_name} ${next.number}`} tone="gold"
                onPress={() => navigation.replace('Skill', { track: next.track, number: next.number })} />
            ) : null}
            {!result.result.passed ? <Button title="Try again" tone="gold" onPress={() => { setPicked({}); setResult(null); }} /> : null}
            <Button title="All lessons" tone="line" onPress={() => navigation.navigate('Main', { screen: 'Learn' })} />
          </Row>
        </>
      ) : null}
    </Card>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title={lesson.title} small={`${lesson.track_name}, lesson ${lesson.number} of 5  ·  ${lesson.level}`} onBack={back} />
      <Screen>
        <T.muted>{lesson.goal}</T.muted>
        <Split main={main} side={side} />
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  num: { width: 24, height: 24, borderRadius: 12, backgroundColor: colors.navy, alignItems: 'center', justifyContent: 'center', marginTop: 1 },
  numText: { color: colors.gold, fontSize: 12, fontWeight: '800' },
  q: { fontSize: 15, fontWeight: '700', color: colors.ink },
  option: { borderWidth: 1.5, borderColor: colors.line, borderRadius: 10, paddingVertical: 10, paddingHorizontal: 12, backgroundColor: colors.card },
  optionOn: { borderColor: colors.navy, backgroundColor: colors.navySoft },
  optionRight: { borderColor: colors.green, backgroundColor: colors.greenSoft },
  optionWrong: { borderColor: colors.red, backgroundColor: colors.redSoft },
  optionText: { fontSize: 14.5, color: colors.ink },
  why: { color: colors.ink, backgroundColor: colors.bg, padding: 8, borderRadius: 8 },
});
