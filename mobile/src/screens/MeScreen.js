import { useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';

import { api, saveToken } from '../api';
import { Button, Card, ErrorBox, errorText, Field, Header, Loading, niceDate, Note, Row, Screen, Split, T, Tag, useApp, useLoad } from '../components';
import { colors } from '../theme';

function Toggle({ label, hint, value, onChange }) {
  return (
    <Row style={{ justifyContent: 'space-between', paddingVertical: 4 }}>
      <View style={{ flex: 1 }}><T.p style={{ fontWeight: '600' }}>{label}</T.p>{hint ? <T.small>{hint}</T.small> : null}</View>
      <Switch value={value} onValueChange={onChange} accessibilityLabel={label}
        trackColor={{ true: colors.green, false: colors.line }} thumbColor={colors.white} />
    </Row>
  );
}

function Stepper({ label, value, onChange, min, max, step = 1 }) {
  return (
    <Row style={{ justifyContent: 'space-between', paddingVertical: 4 }}>
      <T.p style={{ flex: 1, fontWeight: '600' }}>{label}</T.p>
      <Row>
        <Button title="-" small tone="line" onPress={() => onChange(Math.max(min, value - step))} />
        <Text style={s.stepValue}>{value.toLocaleString()}</Text>
        <Button title="+" small tone="line" onPress={() => onChange(Math.min(max, value + step))} />
      </Row>
    </Row>
  );
}

export default function MeScreen({ navigation }) {
  const { setMe, signOut } = useApp();
  const { data, setData, error, reload } = useLoad(() => api.me());
  const messages = useLoad(() => api.messages());
  const [draft, setDraft] = useState({});
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState('');
  const [problem, setProblem] = useState('');
  const [pass, setPass] = useState({ old: '', fresh: '' });
  const [hiredNote, setHiredNote] = useState('');
  const [open, setOpen] = useState(null);
  const me = data?.me;
  const back = () => (navigation.canGoBack() ? navigation.goBack() : navigation.navigate('Main', { screen: 'Today' }));
  if (!me) return <View style={{ flex: 1 }}><Header title="Me" onBack={back} /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const run = async (name, work, done) => {
    setBusy(name); setProblem(''); setNotice('');
    try {
      const result = await work();
      if (result?.me) { setData({ me: result.me }); setMe(result.me); }
      if (done) setNotice(done);
      return result;
    } catch (e) { setProblem(errorText(e)); return null; } finally { setBusy(''); }
  };
  const save = (changes, done = 'Saved.') => run('save', () => api.saveMe(changes), done);
  const value = (key) => (key in draft ? draft[key] : me[key] ?? '');
  const edit = (key) => (text) => setDraft({ ...draft, [key]: text });
  const dirty = Object.keys(draft).length > 0;
  const lines = (key) => (Array.isArray(me[key]) ? me[key].join('\n') : '');
  const saveProfile = () => {
    const changes = { ...draft };
    for (const key of ['target_roles', 'certifications', 'languages', 'awards']) {
      if (key in changes) changes[key] = changes[key].split('\n').map((x) => x.trim()).filter(Boolean);
    }
    save(changes, 'Profile saved. New application packs will use it.').then((ok) => { if (ok) setDraft({}); });
  };
  const changePassword = async () => {
    const result = await run('pass', () => api.password(pass.old, pass.fresh), 'Password changed.');
    if (result?.token) { await saveToken(result.token); setPass({ old: '', fresh: '' }); }
  };

  const search = (
    <>
      <Card tone={me.search_active ? undefined : 'gold'} title={me.search_active ? 'The search is running' : 'The search is stopped'}>
        {me.search_active ? (
          <>
            <T.p>Every Tuesday I look for new jobs, and every day I send your ten minutes. This goes on until you tell me you have a job.</T.p>
            <Field value={hiredNote} onChangeText={setHiredNote} placeholder="Which job? (optional)" />
            <Button title="I got a job!" tone="green" busy={busy === 'hired'} onPress={() => run('hired', () => api.hired(true, hiredNote), 'Congratulations! The search and the daily messages are stopped.')} />
          </>
        ) : (
          <>
            <T.p>You told me you have a job{me.hired_note ? `: ${me.hired_note}` : ''}{me.hired_at ? ` (${niceDate(me.hired_at, true)})` : ''}. No more searches or daily messages.</T.p>
            <Button title="Start the search again" tone="line" busy={busy === 'hired'} onPress={() => run('hired', () => api.hired(false), 'The search is running again.')} />
          </>
        )}
      </Card>
      <Card title="Goals">
        <Stepper label="Applications a week" value={me.weekly_goal} min={1} max={14} onChange={(v) => save({ weekly_goal: v }, '')} />
        <Stepper label="Applications in total" value={me.total_goal} min={me.weekly_goal} max={200} step={5} onChange={(v) => save({ total_goal: v }, '')} />
        <Stepper label="Lowest yearly pay (USD)" value={me.min_salary_usd} min={5000} max={300000} step={5000} onChange={(v) => save({ min_salary_usd: v }, '')} />
        <Toggle label="Ready to move abroad" hint="Keeps the Work abroad list in your week." value={me.open_to_relocation} onChange={(v) => save({ open_to_relocation: v }, '')} />
      </Card>
      <Card title="Messages">
        <Toggle label="WhatsApp" hint={me.phone} value={me.whatsapp_on} onChange={(v) => save({ whatsapp_on: v }, '')} />
        <Toggle label="Email" hint={me.email} value={me.email_on} onChange={(v) => save({ email_on: v }, '')} />
        <T.small>Morning: your plan for the day. Evening: a reminder, only when something is still open. Tuesday: your new jobs.</T.small>
        {messages.data && !messages.data.sending ? <Note text="This copy runs on a laptop, so messages are written but not sent. They go out for real once it is on the server." /> : null}
        {messages.data?.sending && !messages.data.whatsapp_ready ? <Note text="WhatsApp is not set up on the server yet." /> : null}
        <Row wrap>
          <Button title="Send me a test message" small tone="soft" busy={busy === 'test'}
            onPress={() => run('test', () => api.testMessage(), 'Test sent. Look at the list below.').then(messages.reload)} />
          <Button title={open === 'messages' ? 'Hide messages' : 'Show last messages'} small tone="line" onPress={() => setOpen(open === 'messages' ? null : 'messages')} />
        </Row>
        {open === 'messages' ? (messages.data?.messages || []).slice(0, 12).map((m) => (
          <View key={m.id} style={s.message}>
            <Row wrap><Tag label={m.channel === 'whatsapp' ? 'WhatsApp' : 'Email'} tone="navy" /><Tag label={m.ok ? 'Sent' : 'Not sent'} tone={m.ok ? 'green' : 'plain'} /><T.small>{niceDate(m.at)}</T.small></Row>
            <T.small numberOfLines={6}>{m.body}</T.small>
            {m.note ? <T.small style={{ color: colors.amber }}>{m.note}</T.small> : null}
          </View>
        )) : null}
      </Card>
      <Card title="AI helpers">
        <Row style={{ justifyContent: 'space-between' }}><T.h>Claude</T.h><Tag label={me.ai_on ? 'On' : 'Off'} tone={me.ai_on ? 'green' : 'plain'} /></Row>
        <T.small>{me.ai_on
          ? `Claude writes your application packs, reviews your answers and studies your results. Calls today: ${me.ai_calls_today}.`
          : 'No Claude key is set on the server, so application packs are built by rules from your resume. Everything works; with a key the writing becomes personal to each advert.'}</T.small>
        <Row style={{ justifyContent: 'space-between', marginTop: 6 }}><T.h>Free AI on your server</T.h><Tag label={me.ai?.local ? 'On' : 'Off'} tone={me.ai?.local ? 'green' : 'plain'} /></Row>
        <T.small>{me.ai?.local
          ? `A small free model (${me.ai.local_model}) runs on your own server. It writes feedback on your practice answers when Claude is off and answers your questions in the lessons. It never writes your applications, because a small model can invent facts. Answers today: ${me.local_calls_today}.`
          : 'Not switched on. The practice still works: answers are checked against the key points.'}</T.small>
      </Card>
      {me.learned.length ? (
        <Card title="What the search has learned from you">
          <T.small>Words from jobs you saved, applied to or skipped. Green lifts similar jobs, red pushes them down.</T.small>
          <Row wrap>{me.learned.map((w) => <Tag key={w.word} label={`${w.word} ${w.points > 0 ? '+' : ''}${w.points}`} tone={w.points > 0 ? 'green' : 'red'} />)}</Row>
        </Card>
      ) : null}
    </>
  );

  const profile = (
    <>
      <Card title="My profile">
        <T.small>Loaded from your resume. Every application pack is written from what is here, so keep it true and up to date. LinkedIn does not let a program read your page: paste anything missing below.</T.small>
        <Field label="Name" value={value('full_name')} onChangeText={edit('full_name')} />
        <Field label="Headline" value={value('headline')} onChangeText={edit('headline')} />
        <Field label="Phone (WhatsApp)" value={value('phone')} onChangeText={edit('phone')} keyboardType="phone-pad" />
        <Field label="Where you live" value={value('location')} onChangeText={edit('location')} />
        <Field label="Summary" value={value('summary')} onChangeText={edit('summary')} multiline style={{ minHeight: 150 }} />
        <Field label="Jobs I am looking for (one per line)" value={'target_roles' in draft ? draft.target_roles : lines('target_roles')} onChangeText={edit('target_roles')} multiline />
        <Field label="Certifications (one per line)" value={'certifications' in draft ? draft.certifications : lines('certifications')} onChangeText={edit('certifications')} multiline style={{ minHeight: 80 }} />
        <Field label="Languages (one per line)" value={'languages' in draft ? draft.languages : lines('languages')} onChangeText={edit('languages')} multiline style={{ minHeight: 80 }} />
        <Field label="More about me (paste from LinkedIn: projects, results, recommendations)" value={value('extra_notes')} onChangeText={edit('extra_notes')} multiline
          placeholder="Anything true that is not on your resume. Claude uses it when writing." />
        <Button title="Save my profile" onPress={saveProfile} busy={busy === 'save'} disabled={!dirty} />
      </Card>
      <Card title="Experience and skills">
        {me.experience.map((role) => (
          <View key={`${role.company}${role.title}`} style={s.role}>
            <Text style={s.roleTitle}>{role.title}</Text>
            <T.small>{role.company}  ·  {role.start} to {role.end}</T.small>
          </View>
        ))}
        {Object.entries(me.skills).map(([group, items]) => (
          <View key={group} style={{ gap: 4, marginTop: 6 }}><T.label>{group}</T.label><T.small>{items.join(', ')}</T.small></View>
        ))}
        <T.small style={{ marginTop: 6 }}>To change jobs or skills, tell Claude Code what changed. The resume lines are kept as written so no fact drifts.</T.small>
      </Card>
      <Card title="Password">
        <Field label="Current password" value={pass.old} onChangeText={(v) => setPass({ ...pass, old: v })} secureTextEntry />
        <Field label="New password" value={pass.fresh} onChangeText={(v) => setPass({ ...pass, fresh: v })} secureTextEntry hint="8 characters or more." />
        <Row wrap>
          <Button title="Change password" small onPress={changePassword} busy={busy === 'pass'} disabled={!pass.old || pass.fresh.length < 8} />
          <Button title="Sign out" small tone="red" onPress={signOut} />
        </Row>
      </Card>
    </>
  );

  return (
    <View style={{ flex: 1 }}>
      <Header title="Me" small={me.email} onBack={back} />
      <Screen onRefresh={reload}>
        <ErrorBox text={problem || error} />
        {notice ? <Note text={notice} tone="green" /> : null}
        <Split main={search} side={profile} />
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  stepValue: { minWidth: 70, textAlign: 'center', fontSize: 15, fontWeight: '800', color: colors.ink },
  message: { gap: 4, paddingTop: 8, borderTopWidth: 1, borderTopColor: colors.line },
  role: { paddingVertical: 6, borderTopWidth: 1, borderTopColor: colors.line },
  roleTitle: { fontSize: 14.5, fontWeight: '700', color: colors.ink },
});
