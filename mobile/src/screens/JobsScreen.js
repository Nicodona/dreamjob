import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Button, Card, Chips, Empty, ErrorBox, errorText, Field, Grid, Header, Loading, niceDate, Note, openLink, REGION, Row, Score, Screen, T, Tag, TRACK_TONE, useLoad } from '../components';
import { colors } from '../theme';

const ABOUT = {
  fit: 'Your resume already matches these.',
  stretch: 'Close to your skills. A stretch you can grow into.',
  high_pay: 'Well paid and within reach. Many are senior: apply when the stack matches.',
  travel: 'On site abroad. "Cameroon can apply" means they say they help with the visa.',
  ai_training: 'AI training and review work. Sign up once, pass the tests, then take paid tasks.',
};

export function JobCard({ job, onPress }) {
  const [regionText, regionTone] = REGION[job.region] || REGION.maybe;
  return (
    <Card onPress={onPress} label={`${job.title} at ${job.company}`} style={job.picked ? s.picked : null}>
      <Row style={{ alignItems: 'flex-start', gap: 12 }}>
        <Score value={job.score} />
        <View style={{ flex: 1, gap: 3 }}>
          <Text style={s.title} numberOfLines={2}>{job.title}</Text>
          <Text style={s.company} numberOfLines={1}>{job.company}{job.location ? `  ·  ${job.location}` : ''}</Text>
        </View>
      </Row>
      <Row wrap>
        {job.picked ? <Tag label="This week's choice" tone="gold" /> : null}
        {job.chance && !job.is_platform ? <Tag label={job.chance} tone="green" /> : null}
        <Tag label={job.track_name} tone={TRACK_TONE[job.track]} />
        <Tag label={regionText} tone={regionTone} />
        {job.salary_text ? <Tag label={job.salary_text} tone="plain" /> : null}
        {job.state === 'saved' ? <Tag label="Saved" tone="blue" /> : null}
        {job.state === 'started' ? <Tag label="Application started" tone="green" /> : null}
      </Row>
      {job.reasons?.[0] ? <T.small numberOfLines={2}>{job.reasons.slice(0, 2).join(' ')}</T.small> : null}
    </Card>
  );
}

export default function JobsScreen({ navigation }) {
  const [track, setTrack] = useState('all');
  const [show, setShow] = useState('open');
  const { data, error, reload } = useLoad(() => api.jobs({ track: track === 'all' ? undefined : track, show }), [track, show]);
  const [searching, setSearching] = useState('');
  const [notice, setNotice] = useState('');
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ title: '', company: '', url: '', description: '' });
  const [saving, setSaving] = useState(false);
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  const search = async (replan) => {
    setSearching(replan ? 'replan' : 'search'); setNotice('');
    try {
      const result = await api.searchNow(replan);
      setNotice(result.ok ? `Done. I read ${result.read} adverts and kept ${result.kept} for you (${result.new} new).`
        + (replan ? ` Your five for this week were chosen again${result.cleared ? `; ${result.cleared} you had not started were replaced` : ''}.` : '') : result.why);
      await reload();
    } catch (e) { setNotice(errorText(e)); }
    setSearching('');
  };

  const add = async () => {
    if (!form.title.trim()) { setNotice('Give the job title.'); return; }
    setSaving(true);
    try {
      const made = await api.addJob(form);
      setAdding(false); setForm({ title: '', company: '', url: '', description: '' });
      navigation.navigate('Application', { id: made.application.id });
    } catch (e) { setNotice(errorText(e)); }
    setSaving(false);
  };

  const total = data ? Object.values(data.counts).reduce((a, b) => a + b, 0) : 0;
  const options = data ? [{ key: 'all', label: 'All', count: total }, ...data.tracks.map((t) => ({ key: t.key, label: t.name, count: data.counts[t.key] }))] : [];
  const down = data?.last_run ? Object.entries(data.last_run.sources || {}).filter(([, r]) => !r.ok).map(([name]) => name) : [];

  return (
    <View style={{ flex: 1 }}>
      <Header title="Jobs" small={data?.last_run ? `Last search ${niceDate(data.last_run.at)}. A new one every Tuesday.` : 'A new search every Tuesday'} />
      <Screen onRefresh={reload}>
        <ErrorBox text={error} onRetry={reload} />
        {notice ? <Note text={notice} tone="blue" /> : null}
        {down.length ? <T.small>Feeds that did not answer last time: {down.join(', ')}. They will be tried again next search.</T.small> : null}
        <Row wrap>
          <Button title={searching === 'search' ? 'Searching, about a minute...' : 'Find jobs now'} onPress={() => search(false)} busy={searching === 'search'} tone="gold" small
            disabled={(data && !data.search_active) || !!searching} />
          <Button title={searching === 'replan' ? 'Choosing, about a minute...' : 'Choose my five again'} onPress={() => search(true)} busy={searching === 'replan'} tone="soft" small
            disabled={(data && !data.search_active) || !!searching} />
          <Button title={adding ? 'Close' : 'Add a job I found'} onPress={() => setAdding(!adding)} tone="line" small />
          <Button title={show === 'open' ? 'Show saved only' : 'Show all open'} onPress={() => setShow(show === 'open' ? 'saved' : 'open')} tone="line" small />
        </Row>
        {adding ? (
          <Card title="A job you found yourself">
            <T.small>From LinkedIn, a friend or a company site. I will score it and prepare the documents.</T.small>
            <Field label="Job title" value={form.title} onChangeText={(v) => setForm({ ...form, title: v })} placeholder="Backend Engineer" />
            <Field label="Company" value={form.company} onChangeText={(v) => setForm({ ...form, company: v })} placeholder="Company name" />
            <Field label="Link to the advert" value={form.url} onChangeText={(v) => setForm({ ...form, url: v })} autoCapitalize="none" placeholder="https://..." />
            <Field label="The advert's text" value={form.description} onChangeText={(v) => setForm({ ...form, description: v })} multiline
              placeholder="Paste the description here. The more you paste, the better the documents." />
            <Button title="Prepare my application" onPress={add} busy={saving} />
          </Card>
        ) : null}
        {data?.week?.length ? (
          <Card title="Your five for this week" right={<T.small>best chance and best pay</T.small>}>
            {data.week.map((a, index) => (
              <Row key={a.id} style={s.weekRow}>
                <Text style={s.weekNum}>{index + 1}</Text>
                <View style={{ flex: 1 }}>
                  <Text style={s.weekTitle} numberOfLines={2}>{a.title}</Text>
                  <T.small numberOfLines={1}>{a.company}{a.salary_text ? `  ·  ${a.salary_text}` : ''}{a.due_date ? `  ·  planned ${niceDate(a.due_date)}` : ''}</T.small>
                </View>
                {a.chance ? <Tag label={a.chance} tone="green" /> : null}
                <Button title={a.reviewed ? 'Open' : 'Review'} small tone={a.reviewed ? 'soft' : 'gold'} onPress={() => navigation.navigate('Application', { id: a.id })} />
              </Row>
            ))}
          </Card>
        ) : null}
        {data ? <Chips options={options} value={track} onChange={setTrack} /> : null}
        {track !== 'all' ? <T.small>{ABOUT[track]}</T.small> : null}
        {!data && !error ? <Loading /> : null}
        {data && !data.jobs.length ? (
          <Empty title={show === 'saved' ? 'No saved jobs yet' : 'No jobs on this list yet'}
            text={data.last_run ? 'Try another list, or run a new search.' : 'The first search has not run yet. Tap Find jobs now. It takes about a minute.'} />
        ) : null}
        {data?.jobs.length ? <T.label>Other jobs on your list</T.label> : null}
        {data?.jobs.length ? (
          <Grid>
            {data.jobs.map((job) => (
              <JobCard key={job.id} job={job}
                onPress={() => (job.application ? navigation.navigate('Application', { id: job.application }) : navigation.navigate('Job', { id: job.id }))} />
            ))}
          </Grid>
        ) : null}
        {data?.boards ? (
          <Card title="Where the jobs come from">
            <T.small>The search reads these sites every Tuesday. Remote.co does not allow programs to read it, so open it yourself and add any good job with "Add a job I found".</T.small>
            {data.boards.map((board) => (
              <Row key={board.url} style={s.board}>
                <View style={{ flex: 1 }}>
                  <Text style={s.boardName}>{board.name}</Text>
                  <T.small>{board.read ? 'Read by the weekly search' : 'Open it yourself'}</T.small>
                </View>
                <Button title="Open" small tone="line" onPress={() => openLink(board.url)} />
              </Row>
            ))}
          </Card>
        ) : null}
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  weekRow: { gap: 10, paddingVertical: 8, borderTopWidth: 1, borderTopColor: colors.line },
  weekNum: { width: 22, fontSize: 17, fontWeight: '800', color: colors.amber },
  weekTitle: { fontSize: 14.5, fontWeight: '700', color: colors.ink },
  board: { gap: 10, paddingVertical: 7, borderTopWidth: 1, borderTopColor: colors.line },
  boardName: { fontSize: 14.5, fontWeight: '700', color: colors.ink },
  title: { fontSize: 15.5, fontWeight: '700', color: colors.ink, lineHeight: 20 },
  company: { fontSize: 13, color: colors.muted },
  picked: { borderColor: colors.gold, borderWidth: 1.5 },
});
