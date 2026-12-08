import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import { Button, Card, Chips, Empty, ErrorBox, errorText, Field, Grid, Header, Loading, niceDate, Note, REGION, Row, Score, Screen, T, Tag, TRACK_TONE, useLoad } from '../components';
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
  const [searching, setSearching] = useState(false);
  const [notice, setNotice] = useState('');
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ title: '', company: '', url: '', description: '' });
  const [saving, setSaving] = useState(false);
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  const search = async () => {
    setSearching(true); setNotice('');
    try {
      const result = await api.searchNow();
      setNotice(result.ok ? `Done. I read ${result.read} adverts and kept ${result.kept} for you (${result.new} new).` : result.why);
      await reload();
    } catch (e) { setNotice(errorText(e)); }
    setSearching(false);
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
          <Button title={searching ? 'Searching, about a minute...' : 'Find jobs now'} onPress={search} busy={searching} tone="gold" small
            disabled={data && !data.search_active} />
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
        {data?.jobs.some((j) => j.state === 'started') || (data && total && show === 'open') ? (
          <T.small>The jobs chosen for this week are under Track, with their documents ready. Below are the others on your list.</T.small>
        ) : null}
        {data ? <Chips options={options} value={track} onChange={setTrack} /> : null}
        {track !== 'all' ? <T.small>{ABOUT[track]}</T.small> : null}
        {!data && !error ? <Loading /> : null}
        {data && !data.jobs.length ? (
          <Empty title={show === 'saved' ? 'No saved jobs yet' : 'No jobs on this list yet'}
            text={data.last_run ? 'Try another list, or run a new search.' : 'The first search has not run yet. Tap Find jobs now. It takes about a minute.'} />
        ) : null}
        {data?.jobs.length ? (
          <Grid>
            {data.jobs.map((job) => (
              <JobCard key={job.id} job={job}
                onPress={() => (job.application ? navigation.navigate('Application', { id: job.application }) : navigation.navigate('Job', { id: job.id }))} />
            ))}
          </Grid>
        ) : null}
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  title: { fontSize: 15.5, fontWeight: '700', color: colors.ink, lineHeight: 20 },
  company: { fontSize: 13, color: colors.muted },
  picked: { borderColor: colors.gold, borderWidth: 1.5 },
});
