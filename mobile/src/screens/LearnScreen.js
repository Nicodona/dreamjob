import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Bar, Button, Card, Chips, ErrorBox, Header, Loading, Row, Screen, Split, T, Tag, useLoad } from '../components';
import { colors } from '../theme';

const LEVELS = { A1: 'Beginner: greet, introduce yourself, ask', A2: 'Getting by: email, past and future, problems', B1: 'At work: interviews, salary, relocation' };
const WHY = {
  typescript: 'JavaScript with types. You know JavaScript and React, so a week of practice is enough to list it.',
  kubernetes: 'Runs containers at scale. You know Docker, so start with a one node cluster (k3s) and deploy one of your apps.',
  'ci/cd': 'Automatic tests and deploys. Add a GitHub Actions workflow to one of your projects.',
  dbt: 'SQL models for analytics. Rebuild one of your Power BI data sets as dbt models on PostgreSQL.',
  go: 'A simple fast language for back ends. One small API is enough to speak about it honestly.',
  fastapi: 'A Python API framework. With your Django skills, a weekend project covers it.',
  azure: 'A cloud many health and enterprise jobs ask for. The free AZ-900 course is a quick start.',
  gcp: 'Google Cloud. Deploy one small app on Cloud Run to speak about it honestly.',
  snowflake: 'A cloud data warehouse. The free trial and one loaded data set are enough for interviews.',
  spark: 'Big data processing. PySpark feels close to pandas and polars.',
  kafka: 'Streams of events between systems. Learn the ideas (topics, consumers) and run one local example.',
  'machine learning': 'Start with scikit-learn on a data set you know, such as marks or study data.',
  llm: 'Large language models. Build one small tool with an API, which you can then show.',
  redis: 'A fast store for caching and queues. Add caching to one Django view.',
  graphql: 'An alternative to REST. Add one GraphQL endpoint to a Django project.',
};

export default function LearnScreen({ navigation }) {
  const { data, error, reload } = useLoad(() => api.learn());
  const [part, setPart] = useState('stack');
  useFocusEffect(useCallback(() => { reload(); }, [reload]));
  if (!data) return <View style={{ flex: 1 }}><Header title="Learn" /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const groups = ['A1', 'A2', 'B1'].map((level) => ({ level, lessons: data.lessons.filter((l) => l.level === level) }));
  const current = data.lessons.find((l) => l.number === data.current);

  const french = (
    <>
      <Card tone="navy">
        <Text style={s.heroSmall}>French for work</Text>
        <Text style={s.heroTitle}>{current ? `Lesson ${current.number}: ${current.title}` : 'All 30 lessons done. Félicitations !'}</Text>
        <Bar value={data.done} of={data.total} track="rgba(255,255,255,0.16)" />
        <Text style={s.heroText}>{data.done} of {data.total} lessons passed. Five minutes a day takes you to a job interview in French.</Text>
        {current ? <Button title={current.tries ? 'Continue the lesson' : 'Start the lesson'} tone="gold" onPress={() => navigation.navigate('Lesson', { number: current.number })} /> : null}
      </Card>
      {groups.map((group) => (
        <Card key={group.level} title={group.level} right={<T.small>{LEVELS[group.level]}</T.small>}>
          {group.lessons.map((lesson) => {
            const locked = !lesson.done && lesson.number !== data.current;
            return (
              <Pressable key={lesson.number} onPress={() => navigation.navigate('Lesson', { number: lesson.number })}
                accessibilityRole="button" accessibilityLabel={`Lesson ${lesson.number}: ${lesson.title}`}
                style={({ hovered }) => [s.lesson, hovered && { backgroundColor: colors.bg }]}>
                <View style={[s.num, lesson.done && s.numDone, lesson.number === data.current && s.numNow]}>
                  <Text style={[s.numText, (lesson.done || lesson.number === data.current) && { color: colors.white }]}>{lesson.done ? '✓' : lesson.number}</Text>
                </View>
                <Text style={[s.lessonTitle, locked && { color: colors.muted }]} numberOfLines={1}>{lesson.title}</Text>
                {lesson.done ? <T.small>{lesson.quiz_score}%</T.small> : lesson.number === data.current ? <Tag label="Now" tone="gold" /> : null}
              </Pressable>
            );
          })}
        </Card>
      ))}
    </>
  );

  const next = data.stack_next;
  const openSkill = (lesson) => navigation.navigate('Skill', { track: lesson.track, number: lesson.number });
  const stack = (
    <>
      <Card tone="navy">
        <Text style={s.heroSmall}>Your stack</Text>
        <Text style={s.heroTitle}>{next ? `${next.track_name} ${next.number}: ${next.title}` : 'Every stack lesson is done. Well done.'}</Text>
        <Bar value={data.stack_done} of={data.stack_total} track="rgba(255,255,255,0.16)" />
        <Text style={s.heroText}>{data.stack_done} of {data.stack_total} lessons passed. Five minutes a day goes round every part of your stack, the basics first, then what interviewers ask.</Text>
        {next ? <Button title={next.tries ? 'Continue the lesson' : 'Start the lesson'} tone="gold" onPress={() => openSkill(next)} /> : null}
      </Card>
      {data.stack.map((track) => (
        <Card key={track.key} title={track.name} right={<Tag label={`${track.done}/${track.total}`} tone={track.done === track.total ? 'green' : 'plain'} />}>
          <T.small>{track.blurb}</T.small>
          {track.lessons.map((lesson) => {
            const now = next && next.track === lesson.track && next.number === lesson.number;
            return (
              <Pressable key={lesson.number} onPress={() => openSkill(lesson)}
                accessibilityRole="button" accessibilityLabel={`${track.name} lesson ${lesson.number}: ${lesson.title}`}
                style={({ hovered }) => [s.lesson, hovered && { backgroundColor: colors.bg }]}>
                <View style={[s.num, lesson.done && s.numDone, now && s.numNow]}>
                  <Text style={[s.numText, (lesson.done || now) && { color: colors.white }]}>{lesson.done ? '✓' : lesson.number}</Text>
                </View>
                <Text style={s.lessonTitle} numberOfLines={1}>{lesson.title}</Text>
                {lesson.done ? <T.small>{lesson.quiz_score}%</T.small> : now ? <Tag label="Now" tone="gold" /> : lesson.level === 'Interview' ? <Tag label="Interview" tone="plain" /> : null}
              </Pressable>
            );
          })}
        </Card>
      ))}
    </>
  );

  const main = (
    <>
      <Chips options={[{ key: 'stack', label: 'Your stack' }, { key: 'french', label: 'French' }]} value={part} onChange={setPart} />
      {part === 'stack' ? stack : french}
    </>
  );

  const skills = (
    <>
      <Card title="Skills to learn next">
        <T.small>Counted from this week's adverts: what they ask for that your resume does not show yet. One of these, learned with a small project, opens more jobs than ten more applications.</T.small>
        {data.gaps.length ? data.gaps.map((gap) => (
          <View key={gap.skill} style={s.gap}>
            <Row><Text style={s.gapName}>{gap.skill}</Text><Tag label={`${gap.jobs} job${gap.jobs === 1 ? '' : 's'} this week`} tone="gold" /></Row>
            <T.p>{WHY[gap.skill] || 'Build one small project with it, then add it to your profile so the next resumes show it.'}</T.p>
          </View>
        )) : <T.muted>The list appears after the first weekly search.</T.muted>}
      </Card>
      <Card title="How to use your practice">
        <T.p>1. On application days, do the application first. It matters most.</T.p>
        <T.p>2. Answer the interview question aloud first, then type it (3 to 5 minutes).</T.p>
        <T.p>3. Do one stack lesson and its quick check (5 minutes). Ask the AI helper about anything that is not clear.</T.p>
        <T.p>4. Do the French lesson and its quiz (5 minutes).</T.p>
        <T.p>5. After every real interview or test, write down what they asked. That is the best material you will ever get.</T.p>
      </Card>
    </>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title="Learn" small="Your stack, French and the skills employers ask for" />
      <Screen onRefresh={reload}><Split main={main} side={skills} /></Screen>
    </View>
  );
}

const s = StyleSheet.create({
  heroSmall: { color: colors.gold, fontSize: 12, fontWeight: '700', letterSpacing: 1, textTransform: 'uppercase' },
  heroTitle: { color: colors.white, fontSize: 19, fontWeight: '800', marginBottom: 6 },
  heroText: { color: colors.navyText, fontSize: 13, lineHeight: 19, marginBottom: 4 },
  lesson: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 8, borderTopWidth: 1, borderTopColor: colors.line, borderRadius: 8 },
  num: { width: 30, height: 30, borderRadius: 15, backgroundColor: colors.bg, alignItems: 'center', justifyContent: 'center' },
  numDone: { backgroundColor: colors.green },
  numNow: { backgroundColor: colors.navy },
  numText: { fontSize: 12.5, fontWeight: '800', color: colors.muted },
  lessonTitle: { flex: 1, fontSize: 14.5, color: colors.ink, fontWeight: '600' },
  gap: { gap: 4, paddingTop: 10, borderTopWidth: 1, borderTopColor: colors.line },
  gapName: { flex: 1, fontSize: 15.5, fontWeight: '800', color: colors.ink },
});
