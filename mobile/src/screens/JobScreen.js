import { useState } from 'react';
import { Text, View } from 'react-native';

import { api } from '../api';
import { Button, Card, ErrorBox, errorText, Header, Loading, niceDate, Note, openLink, REGION, Row, Score, Screen, Split, T, Tag, TRACK_TONE, useLoad } from '../components';
import { useLayout } from '../layout';
import { colors } from '../theme';

const SKIP = [
  ['not_my_field', 'Not my kind of work'], ['too_senior', 'Too senior'], ['low_pay', 'Pay too low'], ['skipped', 'Other reason'],
];

export default function JobScreen({ navigation, route }) {
  const { id } = route.params;
  const { data, setData, error, reload } = useLoad(() => api.job(id), [id]);
  const [busy, setBusy] = useState('');
  const [skipping, setSkipping] = useState(false);
  const [problem, setProblem] = useState('');
  const { split } = useLayout();
  const job = data?.job;
  const back = () => (navigation.canGoBack() ? navigation.goBack() : navigation.navigate('Main', { screen: 'Jobs' }));

  const act = async (action, body) => {
    setBusy(action); setProblem('');
    try {
      const result = await api.jobAction(id, action, body);
      if (action === 'start') { navigation.replace('Application', { id: result.application.id }); return; }
      if (action === 'skip') { back(); return; }
      setData({ job: result.job });
    } catch (e) { setProblem(errorText(e)); }
    setBusy('');
  };

  if (!job) return <View style={{ flex: 1 }}><Header title="Job" onBack={back} /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;
  const [regionText, regionTone] = REGION[job.region] || REGION.maybe;

  const main = (
    <>
      <Card>
        <Row style={{ alignItems: 'flex-start', gap: 14 }}>
          <Score value={job.score} />
          <View style={{ flex: 1, gap: 4 }}>
            <Text style={{ fontSize: 19, fontWeight: '800', color: colors.ink }}>{job.title}</Text>
            <T.muted>{job.company}{job.location ? `  ·  ${job.location}` : ''}</T.muted>
          </View>
        </Row>
        <Row wrap>
          <Tag label={job.track_name} tone={TRACK_TONE[job.track]} />
          <Tag label={regionText} tone={regionTone} />
          {job.salary_text ? <Tag label={job.salary_text} tone="plain" /> : null}
          {job.posted_at ? <Tag label={`Posted ${niceDate(job.posted_at)}`} tone="plain" /> : null}
          <Tag label={`From ${job.source}`} tone="plain" />
        </Row>
        <T.small>{job.region_note}</T.small>
      </Card>
      <Card title="The advert">
        <T.p selectable>{job.description || 'No description came with this advert. Open it to read more.'}</T.p>
      </Card>
    </>
  );

  const side = (
    <>
      <Card title="What to do">
        <ErrorBox text={problem} />
        {job.region === 'no' ? <Note tone="red" text="This one is not open to people in Cameroon. Skip it unless you know otherwise." /> : null}
        {job.application ? (
          <Button title="Open my application" onPress={() => navigation.navigate('Application', { id: job.application })} tone="gold" />
        ) : (
          <Button title="Prepare my application" onPress={() => act('start')} busy={busy === 'start'} tone="gold" />
        )}
        <T.small>I write the resume, cover letter and form answers for this job. It takes a few seconds.</T.small>
        <Row wrap>
          <Button title="Read the advert on their site" onPress={() => openLink(job.url)} tone="line" small />
          {job.state === 'saved'
            ? <Button title="Remove from saved" onPress={() => act('unsave')} busy={busy === 'unsave'} tone="line" small />
            : job.state === 'new' ? <Button title="Save for later" onPress={() => act('save')} busy={busy === 'save'} tone="line" small /> : null}
          {job.state !== 'started' ? <Button title="Not for me" onPress={() => setSkipping(!skipping)} tone="red" small /> : null}
        </Row>
        {skipping ? (
          <View style={{ gap: 8 }}>
            <T.small>Tell me why. The next searches learn from it.</T.small>
            <Row wrap>{SKIP.map(([key, label]) => <Button key={key} title={label} small tone="soft" onPress={() => act('skip', { reason: key })} busy={busy === 'skip'} />)}</Row>
          </View>
        ) : null}
      </Card>
      <Card title="Why it is on your list">
        {job.reasons.map((reason) => <Row key={reason} style={{ alignItems: 'flex-start' }}><Text style={{ color: colors.green, fontWeight: '800' }}>+</Text><T.p style={{ flex: 1 }}>{reason}</T.p></Row>)}
        {job.gaps.length ? (
          <>
            <T.label style={{ marginTop: 6 }}>It also asks for</T.label>
            <Row wrap>{job.gaps.map((gap) => <Tag key={gap} label={gap} tone="gold" />)}</Row>
            <T.small>Not on your resume yet. Apply anyway when the rest matches: adverts list wishes, not rules.</T.small>
          </>
        ) : null}
      </Card>
    </>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title="Job" onBack={back} />
      <Screen onRefresh={reload}>{split ? <Split main={main} side={side} /> : <>{side}{main}</>}</Screen>
    </View>
  );
}
