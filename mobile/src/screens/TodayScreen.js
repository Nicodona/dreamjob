import { useFocusEffect } from '@react-navigation/native';
import { useCallback } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Bar, Button, Card, Check, ErrorBox, Header, Loading, niceDate, Note, Ring, Row, Screen, Split, T, Tag, useLoad } from '../components';
import { useLayout } from '../layout';
import { colors } from '../theme';

const GREETING = () => {
  const hour = new Date().getHours();
  return hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
};

export default function TodayScreen({ navigation }) {
  const { data, setData, error, reload } = useLoad(() => api.today());
  const { wide } = useLayout();
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  if (!data) return <View style={{ flex: 1 }}><Header title="Today" /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const { progress, tasks, question, lesson, skill, timeline, streak } = data;
  const openTask = (task) => {
    if (task.kind === 'choose') navigation.navigate('Main', { screen: 'Jobs' });
    else if (task.ref) navigation.navigate('Application', { id: task.ref, tab: task.kind === 'followup' ? 'follow' : task.kind === 'interview' ? 'prepare' : 'pack' });
  };
  const toggle = async (task) => {
    setData({ ...data, tasks: tasks.map((t) => (t.key === task.key ? { ...t, done: !t.done } : t)) });
    try { await api.task(task.key, !task.done); } catch { reload(); }
  };
  const parts = [question, skill, lesson].filter(Boolean).length;
  const tenDone = (question && data.question_done ? 1 : 0) + (skill && data.skill_done ? 1 : 0) + (lesson && data.lesson_done ? 1 : 0);
  const left = Math.max(0, progress.week_goal - progress.week_sent);

  const hero = (
    <Card tone="navy" style={s.hero}>
      <Row style={{ gap: 18, alignItems: 'center' }}>
        <Ring value={progress.week_sent} of={progress.week_goal} label="this week" />
        <View style={{ flex: 1, gap: 6 }}>
          <Text style={s.heroTitle}>
            {progress.week_sent >= progress.week_goal ? 'Week goal reached. Well done.'
              : `${left} more application${left === 1 ? '' : 's'} this week`}
          </Text>
          <Text style={s.heroText}>{progress.total_sent} of {progress.total_goal} sent in total</Text>
          <Bar value={progress.total_sent} of={progress.total_goal} track="rgba(255,255,255,0.16)" />
          {streak >= 2 ? <Text style={s.streak}>{streak} days in a row</Text> : null}
        </View>
      </Row>
    </Card>
  );

  const taskCard = (
    <Card title="Applications" right={tasks.length ? `${tasks.filter((t) => t.done).length}/${tasks.length}` : null}>
      {tasks.length ? tasks.map((task) => (
        <View key={task.key} style={s.task}>
          <View style={{ flex: 1 }}><Check done={task.done} text={task.text} onPress={() => toggle(task)} /></View>
          <Button title="Open" small tone="soft" onPress={() => openTask(task)} />
        </View>
      )) : <T.muted>Nothing waits on you today. Look at the jobs list for your next one.</T.muted>}
    </Card>
  );

  const ten = (
    <Card title="Your practice" right={<Tag label={`${tenDone}/${parts} done`} tone={parts && tenDone === parts ? 'green' : 'gold'} />}>
      {question ? (
        <Pressable onPress={() => navigation.navigate('Main', { screen: 'Practice' })} accessibilityRole="button"
          accessibilityLabel="Open today's interview question" style={({ hovered }) => [s.tenRow, hovered && s.tenHover]}>
          <View style={[s.tenIcon, { backgroundColor: colors.purpleSoft }]}><Text style={[s.tenIconText, { color: colors.purple }]}>Q</Text></View>
          <View style={{ flex: 1 }}>
            <T.label>Interview question, 3 to 5 minutes</T.label>
            <Text style={s.tenText} numberOfLines={3}>{question.text}</Text>
          </View>
          <Tag label={data.question_done ? 'Done' : 'Answer'} tone={data.question_done ? 'green' : 'navy'} />
        </Pressable>
      ) : null}
      {skill ? (
        <Pressable onPress={() => navigation.navigate('Skill', { track: skill.track, number: skill.number })} accessibilityRole="button"
          accessibilityLabel="Open today's stack lesson" style={({ hovered }) => [s.tenRow, hovered && s.tenHover]}>
          <View style={[s.tenIcon, { backgroundColor: colors.greenSoft }]}><Text style={[s.tenIconText, { color: colors.green }]}>{'</>'}</Text></View>
          <View style={{ flex: 1 }}>
            <T.label>{skill.track_name} lesson {skill.number}, 5 minutes</T.label>
            <Text style={s.tenText} numberOfLines={2}>{skill.title}</Text>
          </View>
          <Tag label={data.skill_done ? 'Done' : 'Start'} tone={data.skill_done ? 'green' : 'navy'} />
        </Pressable>
      ) : null}
      {lesson ? (
        <Pressable onPress={() => navigation.navigate('Lesson', { number: lesson.number })} accessibilityRole="button"
          accessibilityLabel="Open today's French lesson" style={({ hovered }) => [s.tenRow, hovered && s.tenHover]}>
          <View style={[s.tenIcon, { backgroundColor: colors.blueSoft }]}><Text style={[s.tenIconText, { color: colors.blue }]}>Fr</Text></View>
          <View style={{ flex: 1 }}>
            <T.label>French lesson {lesson.number}, 5 minutes</T.label>
            <Text style={s.tenText} numberOfLines={2}>{lesson.title}</Text>
          </View>
          <Tag label={data.lesson_done ? 'Done' : 'Start'} tone={data.lesson_done ? 'green' : 'navy'} />
        </Pressable>
      ) : <T.muted>All 30 French lessons are done. Bravo.</T.muted>}
    </Card>
  );

  const week = (
    <Card title="This week" right={`Next search: ${niceDate(data.next_search)}`}>
      <View style={s.week}>
        {timeline.map((day) => {
          const count = day.planned.length + day.sent.length;
          return (
            <View key={day.date} style={[s.day, day.today && s.dayToday]}>
              <Text style={[s.dayName, day.today && s.dayNameToday]}>{day.name}</Text>
              <Text style={[s.dayDate, day.today && s.dayNameToday]}>{new Date(`${day.date}T12:00:00`).getDate()}</Text>
              <View style={s.dots}>
                {day.search ? <View style={[s.dot, { backgroundColor: colors.blue }]} /> : null}
                {day.sent.map((a) => <View key={`s${a.id}`} style={[s.dot, { backgroundColor: colors.green }]} />)}
                {day.planned.map((a) => <View key={`p${a.id}`} style={[s.dot, { backgroundColor: colors.gold }]} />)}
                {!count && !day.search ? <View style={[s.dot, { backgroundColor: 'transparent' }]} /> : null}
              </View>
            </View>
          );
        })}
      </View>
      <Row wrap style={{ gap: 14, marginTop: 2 }}>
        <Row><View style={[s.dot, { backgroundColor: colors.blue }]} /><T.small>New jobs</T.small></Row>
        <Row><View style={[s.dot, { backgroundColor: colors.gold }]} /><T.small>Planned</T.small></Row>
        <Row><View style={[s.dot, { backgroundColor: colors.green }]} /><T.small>Sent</T.small></Row>
      </Row>
      {timeline.filter((d) => d.planned.length).map((day) => day.planned.map((a) => (
        <Pressable key={a.id} onPress={() => navigation.navigate('Application', { id: a.id })} accessibilityRole="button"
          style={({ hovered }) => [s.planned, hovered && s.tenHover]}>
          <Text style={s.plannedDay}>{day.name}</Text>
          <Text style={s.plannedText} numberOfLines={1}>{a.title}{a.company ? `, ${a.company}` : ''}</Text>
        </Pressable>
      )))}
    </Card>
  );

  const insight = (
    <Card title="What your results say">
      {data.patterns.map((line) => <T.p key={line}>{line}</T.p>)}
      {data.last_run?.report?.gaps?.length ? (
        <>
          <T.label style={{ marginTop: 6 }}>Skills adverts ask for that your resume does not show</T.label>
          <Row wrap>{data.last_run.report.gaps.map((g) => <Tag key={g.skill} label={`${g.skill} (${g.jobs})`} tone="gold" />)}</Row>
        </>
      ) : null}
    </Card>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header small={niceDate(data.day, true)} title={`${GREETING()}, ${data.me.name}`}
        right={wide ? null : <Button title="Me" small tone="gold" onPress={() => navigation.navigate('Me')} />} />
      <Screen onRefresh={reload}>
        <ErrorBox text={error} onRetry={reload} />
        {!data.me.search_active ? <Note tone="green" text={`The search is stopped because you have a job${data.me.hired_note ? `: ${data.me.hired_note}` : ''}. Congratulations! Turn it back on in Me if you need it again.`} /> : null}
        {!data.last_run && data.me.search_active ? (
          <Note text="No search has run yet. Open Jobs and tap Find jobs now, or wait for Tuesday morning." />
        ) : null}
        <Split main={<>{hero}{taskCard}{ten}</>} side={<>{week}{insight}</>} />
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  hero: { paddingVertical: 20 },
  heroTitle: { color: colors.white, fontSize: 18, fontWeight: '800' },
  heroText: { color: colors.navyText, fontSize: 13 },
  streak: { color: colors.gold, fontSize: 12.5, fontWeight: '700', marginTop: 2 },
  task: { flexDirection: 'row', alignItems: 'center', gap: 8, borderTopWidth: 1, borderTopColor: colors.line, paddingTop: 4 },
  tenRow: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10, borderTopWidth: 1, borderTopColor: colors.line, borderRadius: 8 },
  tenHover: { backgroundColor: colors.bg },
  tenIcon: { width: 42, height: 42, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  tenIconText: { fontWeight: '800', fontSize: 15 },
  tenText: { color: colors.ink, fontSize: 14.5, fontWeight: '600', lineHeight: 20, marginTop: 2 },
  week: { flexDirection: 'row', gap: 4 },
  day: { flex: 1, alignItems: 'center', paddingVertical: 8, borderRadius: 10, backgroundColor: colors.bg, gap: 1 },
  dayToday: { backgroundColor: colors.navy },
  dayName: { fontSize: 11, color: colors.muted, fontWeight: '600' },
  dayDate: { fontSize: 15, color: colors.ink, fontWeight: '800' },
  dayNameToday: { color: colors.white },
  dots: { flexDirection: 'row', gap: 3, marginTop: 4, minHeight: 8, flexWrap: 'wrap', justifyContent: 'center' },
  dot: { width: 8, height: 8, borderRadius: 4 },
  planned: { flexDirection: 'row', gap: 10, alignItems: 'center', paddingVertical: 7, borderTopWidth: 1, borderTopColor: colors.line },
  plannedDay: { width: 34, fontSize: 12, fontWeight: '800', color: colors.amber },
  plannedText: { flex: 1, fontSize: 13.5, color: colors.ink },
});
