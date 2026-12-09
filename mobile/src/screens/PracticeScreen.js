import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useEffect, useRef, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Bar, Button, Card, Chips, ErrorBox, errorText, Field, Header, Loading, niceDate, Note, Row, Screen, Split, T, Tag, useLoad } from '../components';
import { BY, CodeBlock, MONO } from '../learning';
import { colors } from '../theme';

const SOURCE = { real: ['A real interviewer asked you this', 'gold'], ai: ['Written for a job you applied to', 'purple'], bank: ['Common interview question', 'plain'] };

function Feedback({ answer, points, solution, coding }) {
  const f = answer.feedback || {};
  const tone = answer.score >= 7 ? colors.green : answer.score >= 5 ? colors.amber : colors.red;
  return (
    <>
    <Card title="Feedback" right={<Tag label={BY[answer.feedback_by] || BY.template} tone="plain" />}>
      <Row style={{ gap: 14 }}>
        <View style={[s.scoreBox, { borderColor: tone }]}><Text style={[s.scoreNum, { color: tone }]}>{answer.score}</Text><Text style={s.scoreOf}>of 10</Text></View>
        <View style={{ flex: 1 }}>
          <Text style={s.verdict}>{answer.score >= 8 ? 'Strong. This would pass.' : answer.score >= 6 ? 'Good base. One fix makes it strong.' : 'Not there yet. Try it once more.'}</Text>
          <Bar value={answer.score} of={10} tone={tone} />
        </View>
      </Row>
      {f.good?.length ? <><T.label style={{ marginTop: 6 }}>What worked</T.label>{f.good.map((line) => <Row key={line} style={{ alignItems: 'flex-start' }}><Text style={s.plus}>+</Text><T.p style={{ flex: 1 }}>{line}</T.p></Row>)}</> : null}
      {f.improve?.length ? <><T.label style={{ marginTop: 6 }}>To improve</T.label>{f.improve.map((line) => <Row key={line} style={{ alignItems: 'flex-start' }}><Text style={s.arrow}>→</Text><T.p style={{ flex: 1 }}>{line}</T.p></Row>)}</> : null}
      {f.better && coding ? <><T.label style={{ marginTop: 6 }}>Your code, corrected</T.label><CodeBlock code={f.better} lang="python" /></> : null}
      {f.better && !coding ? <><T.label style={{ marginTop: 6 }}>A stronger version of your answer</T.label><T.p selectable style={s.better}>{f.better}</T.p></> : null}
      {(points || f.points)?.length ? <><T.label style={{ marginTop: 6 }}>A strong answer makes these points</T.label>{(points || f.points).map((line) => <T.p key={line}>• {line}</T.p>)}</> : null}
      {answer.feedback_by === 'local' ? <T.small>The AI on your server is small and can be wrong. The model solution and the points above are checked.</T.small> : null}
    </Card>
    {solution ? (
      <Card title="A model solution">
        <CodeBlock code={solution} lang="python" />
        <T.small>Copy it with your own code into a Python file and run it: the "Check it" lines at the end should pass for both.</T.small>
      </Card>
    ) : null}
    </>
  );
}

export default function PracticeScreen() {
  const { data, error, reload } = useLoad(() => api.practice());
  const [question, setQuestion] = useState(null);
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState('');
  const [problem, setProblem] = useState('');
  const [category, setCategory] = useState('today');
  const [seconds, setSeconds] = useState(0);
  const [real, setReal] = useState('');
  const [said, setSaid] = useState('');
  const started = useRef(null);
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  useEffect(() => {
    if (data && !question) setQuestion(data.today);
  }, [data, question]);
  useEffect(() => {
    const timer = setInterval(() => { if (started.current && !result) setSeconds(Math.round((Date.now() - started.current) / 1000)); }, 1000);
    return () => clearInterval(timer);
  }, [result]);

  const type = (value) => { if (!started.current && value) started.current = Date.now(); setText(value); };
  const fresh = (next) => { setQuestion(next); setText(''); setResult(null); setSeconds(0); started.current = null; setProblem(''); setSaid(''); };

  const submit = async () => {
    setBusy('answer'); setProblem('');
    try {
      const done = await api.answer(question.id, text, seconds);
      setResult(done);
      reload();
    } catch (e) { setProblem(errorText(e)); }
    setBusy('');
  };
  const another = async (key = category) => {
    setBusy('next');
    try {
      const got = await api.nextQuestion(key === 'today' ? undefined : key, question?.id);
      if (got.question) fresh(got.question);
    } catch (e) { setProblem(errorText(e)); }
    setBusy('');
  };
  const pick = (key) => { setCategory(key); if (key === 'today') fresh(data.today); else another(key); };
  const rate = async (rating) => {
    try {
      const got = await api.rate(question.id, rating);
      setQuestion({ ...question, rating });
      setSaid(rating === 1 ? 'Noted. More like this one.' : 'Noted. You will not see this one again.');
      if (rating === -1) another();
      else if (got) reload();
    } catch (e) { setProblem(errorText(e)); }
  };
  const addReal = async () => {
    setBusy('real');
    try { const made = await api.realQuestion({ text: real }); setReal(''); fresh(made.question); reload(); } catch (e) { setProblem(errorText(e)); }
    setBusy('');
  };

  if (!data) return <View style={{ flex: 1 }}><Header title="Practice" /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;
  const options = [{ key: 'today', label: "Today's question" }, ...data.categories.filter((c) => c.questions).map((c) => ({ key: c.key, label: c.name }))];
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const coding = !!question?.coding;
  const lines = text.trim() ? text.trim().split('\n').length : 0;
  const [sourceText, sourceTone] = SOURCE[question?.source] || SOURCE.bank;
  const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

  const main = (
    <>
      <Chips options={options} value={category} onChange={pick} />
      {question ? (
        <Card>
          <Row wrap><Tag label={sourceText} tone={sourceTone} />{question.asked_by ? <Tag label={question.asked_by} tone="plain" /> : null}</Row>
          <Text style={s.question}>{question.text}</Text>
          {question.tip ? <Note text={`Tip: ${question.tip}`} tone="blue" /> : null}
          {!result ? (
            <>
              {coding ? (
                <Field value={text} onChangeText={type} multiline style={s.codeInput} autoCapitalize="none" autoCorrect={false} spellCheck={false}
                  placeholder="Write your Python code here, as you would in a live coding interview. Say your plan in a comment first." />
              ) : (
                <Field value={text} onChangeText={type} multiline style={{ minHeight: 170 }}
                  placeholder="Write your answer the way you would say it aloud. Aim for 80 to 150 words." />
              )}
              <Row style={{ justifyContent: 'space-between' }}>
                <T.small>{coding ? `${lines} lines` : `${words} words`}{started.current ? `  ·  ${clock}` : ''}</T.small>
                <T.small>{coding ? 'Most of these take 10 to 20 lines' : 'About one minute of speech is 130 words'}</T.small>
              </Row>
              <ErrorBox text={problem} />
              <Row wrap>
                <Button title="Get feedback" tone="gold" onPress={submit} busy={busy === 'answer'} disabled={text.trim().length < 15} />
                <Button title="Another question" tone="line" onPress={() => another()} busy={busy === 'next'} />
              </Row>
            </>
          ) : (
            <>
              <T.label>Your answer</T.label>
              {coding ? <CodeBlock code={result.answer.answer} lang="python" /> : <T.p selectable>{result.answer.answer}</T.p>}
              <Row wrap>
                <Button title="Try this one again" tone="line" small onPress={() => { setResult(null); started.current = null; setSeconds(0); }} />
                <Button title="Next question" tone="gold" small onPress={() => another()} busy={busy === 'next'} />
              </Row>
            </>
          )}
          <View style={s.rate}>
            <T.small style={{ flex: 1 }}>{said || 'Is this question useful for the jobs you want?'}</T.small>
            <Button title="Useful" small tone={question.rating === 1 ? 'green' : 'line'} onPress={() => rate(1)} />
            <Button title="Not for me" small tone="line" onPress={() => rate(-1)} />
          </View>
        </Card>
      ) : <Card><T.muted>No question to show. Add one you were asked below.</T.muted></Card>}
      {result ? <Feedback answer={result.answer} points={result.good_answer} solution={result.solution} coding={coding} /> : null}
    </>
  );

  const side = (
    <>
      <Card title="Your practice">
        <Row style={{ gap: 20 }}>
          <View><Text style={s.big}>{data.stats.answered}</Text><T.small>answers</T.small></View>
          <View><Text style={s.big}>{data.stats.average ?? '-'}</Text><T.small>average of 10</T.small></View>
        </Row>
        {data.stats.by_category.map((c) => (
          <View key={c.key} style={{ gap: 3 }}>
            <Row style={{ justifyContent: 'space-between' }}><T.small>{c.name} ({c.answered})</T.small><T.small>{c.average}</T.small></Row>
            <Bar value={c.average} of={10} tone={c.average >= 7 ? colors.green : colors.gold} height={6} />
          </View>
        ))}
        <T.small>{data.ai?.claude ? 'Claude writes the feedback on your answers.'
          : data.ai?.local ? 'The small AI on your server writes the feedback (about a minute). If it does not answer, the app checks your answer against the key points.'
            : 'Feedback checks your answer against the key points. With an AI helper on the server it becomes a written review of your own words.'}</T.small>
      </Card>
      <Card title="A question from a real interview">
        <T.small>Write down every question an interviewer asks you. Real questions come back first.</T.small>
        <Field value={real} onChangeText={setReal} multiline style={{ minHeight: 70 }} placeholder="What did they ask?" />
        <Button title="Add and answer it now" small onPress={addReal} busy={busy === 'real'} disabled={real.trim().length < 8} />
      </Card>
      {data.answers.length ? (
        <Card title="Recent answers">
          {data.answers.slice(0, 6).map((a) => (
            <View key={a.id} style={s.past}>
              <View style={[s.pastScore, { backgroundColor: a.score >= 7 ? colors.greenSoft : colors.goldSoft }]}><Text style={s.pastNum}>{a.score}</Text></View>
              <View style={{ flex: 1 }}>
                <T.p numberOfLines={2}>{a.question.text}</T.p>
                <T.small>{niceDate(a.created_at)}</T.small>
              </View>
              <Button title="Redo" small tone="line" onPress={() => fresh(a.question)} />
            </View>
          ))}
        </Card>
      ) : null}
    </>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title="Practice" small="One real question a day" />
      <Screen onRefresh={reload}><Split main={main} side={side} /></Screen>
    </View>
  );
}

const s = StyleSheet.create({
  question: { fontSize: 19, fontWeight: '800', color: colors.ink, lineHeight: 26 },
  rate: { flexDirection: 'row', alignItems: 'center', gap: 8, borderTopWidth: 1, borderTopColor: colors.line, paddingTop: 10, flexWrap: 'wrap' },
  scoreBox: { width: 70, height: 70, borderRadius: 16, borderWidth: 3, alignItems: 'center', justifyContent: 'center' },
  scoreNum: { fontSize: 26, fontWeight: '800', lineHeight: 28 },
  scoreOf: { fontSize: 10, color: colors.muted },
  verdict: { fontSize: 15, fontWeight: '700', color: colors.ink, marginBottom: 8 },
  plus: { color: colors.green, fontWeight: '800' },
  arrow: { color: colors.blue, fontWeight: '800' },
  better: { backgroundColor: colors.greenSoft, padding: 12, borderRadius: 10 },
  codeInput: { minHeight: 220, fontFamily: MONO, fontSize: 14 },
  big: { fontSize: 26, fontWeight: '800', color: colors.ink },
  past: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 6, borderTopWidth: 1, borderTopColor: colors.line },
  pastScore: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  pastNum: { fontWeight: '800', color: colors.ink },
});
