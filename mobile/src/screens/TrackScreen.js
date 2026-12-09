import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Bar, Button, Card, Chips, daysFrom, Empty, ErrorBox, Grid, Header, Loading, niceDate, Row, Screen, STAGE_TONE, T, Tag, TRACK_TONE, useLoad } from '../components';
import { colors } from '../theme';

const GROUPS = [
  { key: 'todo', label: 'To send', stages: ['to_apply', 'preparing'] },
  { key: 'sent', label: 'Waiting', stages: ['applied'] },
  { key: 'live', label: 'In talks', stages: ['assessment', 'interview', 'offer'] },
  { key: 'closed', label: 'Closed', stages: ['rejected', 'no_reply'] },
];

function when(a) {
  if (a.stage === 'to_apply' || a.stage === 'preparing') {
    const days = daysFrom(a.due_date);
    if (days == null) return 'No day planned';
    if (days < 0) return `Planned ${-days} day${days === -1 ? '' : 's'} ago`;
    return days === 0 ? 'Planned for today' : days === 1 ? 'Planned for tomorrow' : `Planned for ${niceDate(a.due_date)}`;
  }
  if (a.applied_at) return `Sent ${niceDate(a.applied_at)}`;
  return '';
}

export default function TrackScreen({ navigation }) {
  const { data, error, reload } = useLoad(() => api.applications());
  const [group, setGroup] = useState('todo');
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  if (!data) return <View style={{ flex: 1 }}><Header title="My applications" /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;
  const { applications, progress, patterns, followups } = data;
  const inGroup = (g) => applications.filter((a) => g.stages.includes(a.stage));
  const options = GROUPS.map((g) => ({ key: g.key, label: g.label, count: inGroup(g).length }));
  const rows = inGroup(GROUPS.find((g) => g.key === group));
  const dueNow = followups.filter((f) => daysFrom(f.due_on) <= 0);

  return (
    <View style={{ flex: 1 }}>
      <Header title="My applications" small={`${progress.total_sent} of ${progress.total_goal} sent`} />
      <Screen onRefresh={reload}>
        <ErrorBox text={error} onRetry={reload} />
        <Grid>
          <Card key="goal" title="Your goal">
            <Row style={{ justifyContent: 'space-between' }}>
              <T.muted>This week</T.muted><Text style={s.count}>{progress.week_sent} / {progress.week_goal}</Text>
            </Row>
            <Bar value={progress.week_sent} of={progress.week_goal} />
            <Row style={{ justifyContent: 'space-between', marginTop: 4 }}>
              <T.muted>In total</T.muted><Text style={s.count}>{progress.total_sent} / {progress.total_goal}</Text>
            </Row>
            <Bar value={progress.total_sent} of={progress.total_goal} tone={colors.green} />
          </Card>
          <Card key="say" title="What your results say">
            {patterns.lines.map((line) => <T.p key={line}>{line}</T.p>)}
          </Card>
        </Grid>
        {dueNow.length ? (
          <Card title="Follow-ups to send now" tone="gold">
            {dueNow.map((f) => (
              <Row key={f.id} style={{ justifyContent: 'space-between' }}>
                <T.p style={{ flex: 1 }} numberOfLines={2}>{f.company || f.title}: {f.subject}</T.p>
                <Button title="Open" small onPress={() => navigation.navigate('Application', { id: f.application, tab: 'follow' })} />
              </Row>
            ))}
          </Card>
        ) : null}
        <Chips options={options} value={group} onChange={setGroup} />
        {!rows.length ? (
          <Empty title="Nothing here yet"
            text={group === 'todo' ? 'Pick a job from the Jobs list and I will prepare its documents.' : 'Applications move here as you go.'}
            action={group === 'todo' ? <Button title="See the jobs" tone="gold" onPress={() => navigation.navigate('Main', { screen: 'Jobs' })} /> : null} />
        ) : (
          <Grid>
            {rows.map((a) => (
              <Card key={a.id} onPress={() => navigation.navigate('Application', { id: a.id })} label={`${a.title} at ${a.company}`}>
                <Text style={s.title} numberOfLines={2}>{a.title}</Text>
                <T.muted numberOfLines={1}>{a.company}</T.muted>
                <Row wrap>
                  <Tag label={a.stage_name} tone={STAGE_TONE[a.stage]} />
                  <Tag label={a.track_name} tone={TRACK_TONE[a.track]} />
                  {a.next_followup && daysFrom(a.next_followup.due_on) <= 0 ? <Tag label="Follow-up due" tone="gold" /> : null}
                  {(a.stage === 'to_apply' || a.stage === 'preparing') ? <Tag label={a.reviewed ? 'Documents ready' : 'Review the documents'} tone={a.reviewed ? 'green' : 'gold'} /> : null}
                </Row>
                <Row style={{ justifyContent: 'space-between' }}>
                  <T.small>{when(a)}</T.small>
                  {a.steps && (a.stage === 'to_apply' || a.stage === 'preparing') ? <T.small>{a.steps_done}/{a.steps} steps</T.small> : null}
                </Row>
              </Card>
            ))}
          </Grid>
        )}
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  title: { fontSize: 15.5, fontWeight: '700', color: colors.ink, lineHeight: 20 },
  count: { fontSize: 15, fontWeight: '800', color: colors.ink },
});
