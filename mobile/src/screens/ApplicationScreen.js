import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { api } from '../api';
import {
  Button, Card, Check, Chips, CopyButton, daysFrom, ErrorBox, errorText, Field, Header, Loading, mailLink, niceDate, Note, openLink,
  REGION, Row, Screen, Split, STAGE_TONE, T, Tag, TRACK_TONE, useApp, useLoad,
} from '../components';
import { useLayout } from '../layout';
import { colors } from '../theme';

const TABS = [
  { key: 'pack', label: 'Documents' }, { key: 'answers', label: 'Form answers' }, { key: 'follow', label: 'Follow-ups' },
  { key: 'prepare', label: 'Interview' }, { key: 'story', label: 'History' },
];

// One block of prepared text that can be copied or edited in place.
function TextBlock({ title, text, onSave, hint }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(text);
  const [busy, setBusy] = useState(false);
  const save = async () => { setBusy(true); await onSave(draft); setBusy(false); setEditing(false); };
  return (
    <Card title={title} right={(
      <Row>
        {editing ? null : <CopyButton text={text} />}
        {onSave ? <Button title={editing ? 'Cancel' : 'Edit'} small tone="line" onPress={() => { setDraft(text); setEditing(!editing); }} /> : null}
      </Row>
    )}>
      {hint ? <T.small>{hint}</T.small> : null}
      {editing ? (
        <>
          <Field value={draft} onChangeText={setDraft} multiline style={{ minHeight: 220 }} />
          <Button title="Save my version" onPress={save} busy={busy} small />
        </>
      ) : <T.p selectable>{text}</T.p>}
    </Card>
  );
}

// The resume made for this job, part by part. Employers, titles and dates
// stay as they are on the profile; the words under each job can change.
function ResumeCard({ pack, onSave, onPreview }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const start = () => {
    setDraft({
      headline: pack.headline || '',
      summary: pack.summary || '',
      skills: (pack.skills_first || []).join(', '),
      jobs: (pack.experience || []).map((job) => (job.bullets || []).join('\n')),
    });
    setEditing(true);
  };
  const save = async () => {
    setBusy(true);
    await onSave({
      headline: draft.headline.trim(),
      summary: draft.summary.trim(),
      skills_first: draft.skills.split(',').map((x) => x.trim()).filter(Boolean),
      experience: draft.jobs.map((text) => ({ bullets: text.split('\n').map((x) => x.replace(/^[-•\s]+/, '').trim()).filter(Boolean) })),
    });
    setBusy(false);
    setEditing(false);
  };
  return (
    <Card title="Resume" right={(
      <Row>
        <Button title="Preview PDF" small tone="line" onPress={onPreview} />
        <Button title={editing ? 'Cancel' : 'Edit'} small tone={editing ? 'line' : 'soft'} onPress={() => (editing ? setEditing(false) : start())} />
      </Row>
    )}>
      {editing ? (
        <>
          <Field label="Headline (under your name)" value={draft.headline} onChangeText={(v) => setDraft({ ...draft, headline: v })} />
          <Field label="Professional summary" value={draft.summary} onChangeText={(v) => setDraft({ ...draft, summary: v })} multiline style={{ minHeight: 140 }} />
          <Field label="Skills shown first (separate with commas)" value={draft.skills} onChangeText={(v) => setDraft({ ...draft, skills: v })} multiline style={{ minHeight: 80 }} />
          {(pack.experience || []).map((job, index) => (
            <Field key={`${job.company}${job.title}`} label={`${job.title}, ${job.company} (one line per point)`}
              value={draft.jobs[index]} multiline style={{ minHeight: 110 }}
              onChangeText={(v) => setDraft({ ...draft, jobs: draft.jobs.map((x, i) => (i === index ? v : x)) })} />
          ))}
          <T.small>Employers, job titles and dates come from your profile and cannot be changed here, so no fact drifts.</T.small>
          <Button title="Save my resume" onPress={save} busy={busy} />
        </>
      ) : (
        <>
          <T.label>Headline</T.label>
          <T.p selectable style={{ fontWeight: '700' }}>{pack.headline}</T.p>
          <T.label>Summary</T.label>
          <T.p selectable>{pack.summary}</T.p>
          <T.label>Skills shown first</T.label>
          <Row wrap>{(pack.skills_first || []).map((skill) => <Tag key={skill} label={skill} tone="plain" />)}</Row>
          <T.label>Experience</T.label>
          {(pack.experience || []).map((job) => (
            <View key={`${job.company}${job.title}`} style={s.job}>
              <Text style={s.jobTitle}>{job.title}, {job.company}</Text>
              <T.small>{job.start} to {job.end}</T.small>
              {(job.bullets || []).map((line) => <T.p key={line} selectable>• {line}</T.p>)}
            </View>
          ))}
        </>
      )}
    </Card>
  );
}

export default function ApplicationScreen({ navigation, route }) {
  const { id } = route.params;
  const { me } = useApp();
  const { split } = useLayout();
  const { data, setData, error, reload } = useLoad(() => api.application(id), [id]);
  const [tab, setTab] = useState(route.params.tab || 'pack');
  const [busy, setBusy] = useState('');
  const [problem, setProblem] = useState('');
  const [closing, setClosing] = useState(null);
  const [notes, setNotes] = useState(null);
  const [real, setReal] = useState('');
  const [test, setTest] = useState(null);
  const a = data?.application;
  const back = () => (navigation.canGoBack() ? navigation.goBack() : navigation.navigate('Main', { screen: 'Track' }));
  if (!a) return <View style={{ flex: 1 }}><Header title="Application" onBack={back} /><Screen><ErrorBox text={error} onRetry={reload} />{error ? null : <Loading />}</Screen></View>;

  const run = async (name, work) => {
    setBusy(name); setProblem('');
    try {
      const result = await work();
      if (result?.application) setData({ application: result.application });
      return result;
    } catch (e) { setProblem(errorText(e)); return null; } finally { setBusy(''); }
  };
  const save = (changes) => run('save', () => api.saveApplication(id, changes));
  const move = (stage, reason) => run(stage, () => api.stage(id, stage, reason)).then(() => setClosing(null));
  const savePack = (part) => save({ pack: part });
  const tick = (key) => save({ checklist: a.checklist.map((s) => (s.key === key ? { ...s, done: !s.done } : s)) });
  const approve = (yes) => run('approve', () => api.saveApplication(id, { pack: { reviewed: yes } }));
  // Opens a file, and ticks the "download" step the first time.
  const download = (link) => {
    openLink(link);
    if (a.checklist.some((step) => step.key === 'download' && !step.done)) {
      save({ checklist: a.checklist.map((step) => (step.key === 'download' ? { ...step, done: true } : step)) });
    }
  };

  const pack = a.pack || {};
  const open = a.stage === 'to_apply' || a.stage === 'preparing';
  const closed = ['rejected', 'no_reply', 'offer', 'withdrawn'].includes(a.stage);
  const job = a.job_info;
  const [regionText, regionTone] = REGION[job?.region] || REGION.maybe;
  const email = pack.email || {};
  const reviewed = !!a.reviewed;

  const head = (
    <Card>
      <Text style={s.title}>{a.title}</Text>
      <T.muted>{a.company}{job?.location ? `  ·  ${job.location}` : ''}</T.muted>
      <Row wrap>
        <Tag label={a.stage_name} tone={STAGE_TONE[a.stage]} />
        <Tag label={a.track_name} tone={TRACK_TONE[a.track]} />
        {job ? <Tag label={regionText} tone={regionTone} /> : null}
        {job?.salary_text ? <Tag label={job.salary_text} tone="plain" /> : null}
        {a.chance ? <Tag label={a.chance} tone="green" /> : null}
        {open && a.due_date ? <Tag label={`Planned ${niceDate(a.due_date)}`} tone="gold" /> : null}
        {a.applied_at ? <Tag label={`Sent ${niceDate(a.applied_at)}`} tone="plain" /> : null}
      </Row>
      {job?.region_note ? <T.small>{job.region_note}</T.small> : null}
    </Card>
  );

  const actions = (
    <Card title={open ? 'Steps' : 'Where it stands'}>
      <ErrorBox text={problem} />
      {open ? a.checklist.map((step) => <Check key={step.key} done={step.done} text={step.text} onPress={() => tick(step.key)} />) : null}
      {open ? (
        <>
          {!reviewed ? <Note tone="blue" text="Start with the Documents tab: review, then download." /> : null}
          <Row wrap>
            {a.url ? <Button title={job?.is_platform ? 'Open their sign up page' : 'Open the application page'} tone="line" small onPress={() => openLink(a.url)} /> : null}
          </Row>
          <Button title="I have applied" tone={reviewed ? 'gold' : 'line'} onPress={() => move('applied')} busy={busy === 'applied'} />
          <T.small>Tap it only after you sent it. The follow-up messages are then planned for you.</T.small>
        </>
      ) : null}
      {a.stage === 'applied' ? (
        <>
          <T.p>Sent. Now it is their move. I will remind you when a follow-up is due.</T.p>
          <Row wrap>
            <Button title="They sent a test" small tone="soft" onPress={() => move('assessment')} busy={busy === 'assessment'} />
            <Button title="I got an interview" small tone="soft" onPress={() => move('interview')} busy={busy === 'interview'} />
          </Row>
        </>
      ) : null}
      {a.stage === 'assessment' ? (
        <Row wrap>
          <Button title="I got an interview" small tone="soft" onPress={() => move('interview')} busy={busy === 'interview'} />
          <Button title="Describe the test I took" small tone="line" onPress={() => { setTab('prepare'); setTest({ name: `${a.company} test`, kind: 'test', result: 'waiting', asked: '', went_well: '', was_hard: '' }); }} />
        </Row>
      ) : null}
      {a.stage === 'interview' ? (
        <>
          <T.p>Interview stage. Practise their likely questions under Interview, and send the thank you note after.</T.p>
          <Button title="I got an offer!" tone="green" onPress={() => move('offer')} busy={busy === 'offer'} />
        </>
      ) : null}
      {a.stage === 'offer' ? <Note tone="green" text="An offer. Congratulations! When you accept, tell the app in Me that you have a job, and the search stops." /> : null}
      {!closed ? (
        closing ? (
          <View style={{ gap: 8 }}>
            <T.label>What happened?</T.label>
            <Row wrap>
              {Object.entries(a.reasons).map(([key, label]) => (
                <Button key={key} title={label} small tone="soft" busy={busy === 'rejected' || busy === 'no_reply'}
                  onPress={() => move(key === 'no_reply' ? 'no_reply' : 'rejected', key)} />
              ))}
            </Row>
            <Row wrap>
              <Button title="I decided not to apply" small tone="line" onPress={() => move('withdrawn')} />
              <Button title="Cancel" small tone="line" onPress={() => setClosing(null)} />
            </Row>
          </View>
        ) : <Button title="It did not work out" small tone="red" onPress={() => setClosing(true)} style={{ alignSelf: 'flex-start' }} />
      ) : null}
      {closed && a.stage !== 'offer' ? <Button title="Reopen" small tone="line" style={{ alignSelf: 'flex-start' }} onPress={() => move(a.applied_at ? 'applied' : 'to_apply')} /> : null}
    </Card>
  );

  const reviewCard = a.review?.likely_reasons ? (
    <Card title="What to learn from this one" right={<Tag label={a.review.by === 'ai' ? 'By Claude' : 'From the facts'} tone="plain" />}>
      <T.label>Most likely</T.label>
      {a.review.likely_reasons.map((line) => <T.p key={line}>{line}</T.p>)}
      <T.label style={{ marginTop: 6 }}>Change next time</T.label>
      {a.review.change_next_time.map((line) => <Row key={line} style={{ alignItems: 'flex-start' }}><Text style={s.arrow}>→</Text><T.p style={{ flex: 1 }}>{line}</T.p></Row>)}
      {a.review.keep_doing?.length ? <><T.label style={{ marginTop: 6 }}>Keep doing</T.label>{a.review.keep_doing.map((line) => <T.p key={line}>{line}</T.p>)}</> : null}
    </Card>
  ) : null;

  const notesCard = (
    <Card title="My notes">
      <Field value={notes ?? a.notes} onChangeText={setNotes} multiline style={{ minHeight: 90 }}
        placeholder="Who you spoke to, what they said, the salary they named..." />
      {notes != null && notes !== a.notes ? <Button title="Save notes" small onPress={() => save({ notes }).then(() => setNotes(null))} busy={busy === 'save'} /> : null}
    </Card>
  );

  const gate = reviewed ? (
    <Card title="Your documents are ready" tone="gold" right={<Tag label={a.pack_by === 'ai' ? 'Written by Claude' : 'Built from your resume'} tone="plain" />}>
      <T.p>Download them, then follow the steps. If you change anything below, the files follow your changes.</T.p>
      <Row wrap>
        <Button title="Resume (PDF)" small onPress={() => download(a.files.resume_pdf)} />
        <Button title="Cover letter (PDF)" small onPress={() => download(a.files.letter_pdf)} />
        <Button title="Form answers (PDF)" small tone="soft" onPress={() => download(a.files.answers_pdf)} />
      </Row>
      <Row wrap>
        <Button title="Resume (Word)" small tone="line" onPress={() => download(a.files.resume_docx)} />
        <Button title="Cover letter (Word)" small tone="line" onPress={() => download(a.files.letter_docx)} />
        {a.url ? <Button title={job?.is_platform ? 'Open their sign up page' : 'Open the application page'} small tone="line" onPress={() => openLink(a.url)} /> : null}
      </Row>
      <Button title="I want to review them again" small tone="line" style={{ alignSelf: 'flex-start' }} busy={busy === 'approve'} onPress={() => approve(false)} />
    </Card>
  ) : (
    <Card title="Step 1: review your documents" tone="navy">
      <Text style={s.gateText}>
        Read the resume, the cover letter and the form answers. Change anything that is not true or does not sound like you.
        When they are right, tap "My documents are ready" and the downloads open.
      </Text>
      <Row wrap>
        <Button title="Preview the resume" small tone="soft" onPress={() => openLink(a.files.resume_view)} />
        <Button title="Preview the cover letter" small tone="soft" onPress={() => openLink(a.files.letter_view)} />
      </Row>
      <Button title="My documents are ready" tone="gold" busy={busy === 'approve'} onPress={() => approve(true)} />
    </Card>
  );

  const packTab = (
    <>
      {gate}
      {pack.advice?.length ? <Card title="Tips for this one" tone="gold">{pack.advice.map((line) => <T.p key={line}>{line}</T.p>)}</Card> : null}
      <ResumeCard pack={pack} onSave={savePack} onPreview={() => openLink(a.files.resume_view)} />
      <TextBlock title="Cover letter" text={pack.cover_letter} onSave={(v) => savePack({ cover_letter: v })}
        hint="Read it aloud once. Change any sentence that does not sound like you." />
      {me?.ai_on ? <Button title="Write everything again with Claude" small tone="soft" style={{ alignSelf: 'flex-start' }} busy={busy === 'pack'} onPress={() => run('pack', () => api.rewritePack(id))} /> : null}
      <Card title="Email to send with your resume" right={<CopyButton text={`${email.subject}\n\n${email.body}`} />}>
        <T.label>Subject</T.label><T.p selectable>{email.subject}</T.p>
        <T.label>Message</T.label><T.p selectable>{email.body}</T.p>
        <Button title="Open in my email app" small tone="soft" style={{ alignSelf: 'flex-start' }}
          onPress={() => openLink(mailLink(a.contact_email, email.subject, email.body))} />
        <T.small>It opens a new email from your own address. Attach the two PDF files before you send.</T.small>
      </Card>
    </>
  );

  const answersTab = (
    <>
      <Note tone="blue" text="Forms ask the same questions again and again. Copy an answer, paste it, then fix anything in [square brackets] so it is true for this company." />
      {reviewed ? <Button title="Download all answers (PDF)" small tone="soft" style={{ alignSelf: 'flex-start' }} onPress={() => download(a.files.answers_pdf)} /> : null}
      {(pack.answers || []).map((item, index) => (
        <Card key={item.q} title={item.q} right={<CopyButton text={item.a} />}>
          <T.p selectable>{item.a}</T.p>
          <Button title="Edit" small tone="line" style={{ alignSelf: 'flex-start' }} onPress={() => setTest({ editAnswer: index, text: item.a })} />
          {test?.editAnswer === index ? (
            <>
              <Field value={test.text} onChangeText={(v) => setTest({ ...test, text: v })} multiline />
              <Button title="Save" small onPress={() => savePack({ answers: pack.answers.map((x, i) => (i === index ? { ...x, a: test.text } : x)) }).then(() => setTest(null))} />
            </>
          ) : null}
        </Card>
      ))}
    </>
  );

  const followTab = (
    <>
      {!a.followups.length ? <Card><T.muted>Follow-up messages are written the moment you tap "I have applied": one for a week later, one for two weeks later.</T.muted></Card> : null}
      {a.followups.map((f) => {
        const days = daysFrom(f.due_on);
        const due = f.state === 'due';
        return (
          <Card key={f.id} title={f.subject}
            right={<Tag label={f.state === 'done' ? 'Sent' : f.state === 'skipped' ? 'Not needed' : days <= 0 ? 'Send now' : `On ${niceDate(f.due_on)}`}
              tone={f.state === 'done' ? 'green' : f.state === 'skipped' ? 'plain' : days <= 0 ? 'gold' : 'navy'} />}>
            {f.kind === 'check' ? <T.p>{f.body}</T.p> : (
              <>
                <T.label>By email</T.label>
                <T.p selectable>{f.body}</T.p>
                {f.short_text ? <><T.label>Short, for WhatsApp or LinkedIn</T.label><T.p selectable>{f.short_text}</T.p></> : null}
              </>
            )}
            {due && f.kind === 'check' ? (
              <Row wrap>
                {a.url ? <Button title="Open their site" small tone="soft" onPress={() => openLink(a.url)} /> : null}
                <Button title="Done" small tone="green" busy={busy === `f${f.id}`} onPress={() => run(`f${f.id}`, () => api.followup(f.id, 'done')).then(reload)} />
              </Row>
            ) : null}
            {due && f.kind !== 'check' ? (
              <Row wrap>
                <CopyButton text={f.body} label="Copy email" />
                {f.short_text ? <CopyButton text={f.short_text} label="Copy short message" /> : null}
                <Button title="Open in my email app" small tone="soft" onPress={() => openLink(mailLink(a.contact_email, f.subject, f.body))} />
                <Button title="I sent it" small tone="green" busy={busy === `f${f.id}`} onPress={() => run(`f${f.id}`, () => api.followup(f.id, 'done')).then(reload)} />
                <Button title="Skip" small tone="line" onPress={() => run(`f${f.id}`, () => api.followup(f.id, 'skipped')).then(reload)} />
              </Row>
            ) : null}
          </Card>
        );
      })}
      {job?.is_platform ? null : (
      <Card title="Who to write to">
        <Field label="Their email, if you have one" value={a.contact_email} autoCapitalize="none" keyboardType="email-address"
          onChangeText={(v) => setData({ application: { ...a, contact_email: v } })} onBlur={() => save({ contact_email: a.contact_email })} placeholder="recruiter@company.com" />
        <T.small>No address? Search LinkedIn for a recruiter or the team lead at {a.company || 'the company'} and send the short message.</T.small>
      </Card>
      )}
    </>
  );

  const addReal = () => run('real', async () => {
    await api.realQuestion({ text: real, application: id });
    setReal('');
    return api.application(id);
  });
  const addTest = () => run('test', async () => {
    await api.addAssessment({ ...test, application: id });
    setTest(null);
    return api.application(id);
  });

  const prepareTab = (
    <>
      <Card title="Questions to practise for this job">
        {a.questions.length ? a.questions.map((q) => (
          <View key={q.id} style={s.q}>
            <T.p style={{ flex: 1 }}>{q.text}</T.p>
            <Tag label={q.source === 'real' ? 'They asked this' : q.source === 'ai' ? 'Likely' : 'Bank'} tone={q.source === 'real' ? 'gold' : 'plain'} />
          </View>
        )) : <T.muted>{me?.ai_on ? 'Questions written for this job appear when you reach the interview stage.' : 'Questions you write down from their interview appear here, and come first in your daily practice.'}</T.muted>}
        <Button title="Practise now" small tone="soft" style={{ alignSelf: 'flex-start' }} onPress={() => navigation.navigate('Main', { screen: 'Practice' })} />
      </Card>
      <Card title="A question they asked me">
        <Field value={real} onChangeText={setReal} multiline style={{ minHeight: 70 }} placeholder="Write it as you remember it. It will come back in your daily practice." />
        <Button title="Add to my practice" small onPress={addReal} busy={busy === 'real'} disabled={real.trim().length < 8} />
      </Card>
      <Card title="Tests and interviews I took">
        {a.assessments.map((x) => (
          <View key={x.id} style={{ gap: 4, paddingBottom: 8, borderBottomWidth: 1, borderBottomColor: colors.line }}>
            <Row><Text style={s.testName}>{x.name}</Text><Tag label={x.result === 'passed' ? 'Passed' : x.result === 'failed' ? 'Not passed' : 'Waiting'} tone={x.result === 'passed' ? 'green' : x.result === 'failed' ? 'red' : 'plain'} /></Row>
            {(x.lessons?.lessons || []).map((line) => <T.p key={line}>{line}</T.p>)}
            {(x.lessons?.practice || []).map((line) => <Row key={line} style={{ alignItems: 'flex-start' }}><Text style={s.arrow}>→</Text><T.p style={{ flex: 1 }}>{line}</T.p></Row>)}
          </View>
        ))}
        {test && test.editAnswer == null ? (
          <>
            <Field label="Name" value={test.name} onChangeText={(v) => setTest({ ...test, name: v })} />
            <Chips value={test.kind} onChange={(v) => setTest({ ...test, kind: v })} options={[{ key: 'test', label: 'Test' }, { key: 'screening', label: 'Screening call' }, { key: 'interview', label: 'Interview' }]} />
            <Chips value={test.result} onChange={(v) => setTest({ ...test, result: v })} options={[{ key: 'waiting', label: 'Waiting for the result' }, { key: 'passed', label: 'Passed' }, { key: 'failed', label: 'Not passed' }]} />
            <Field label="What they asked (one question per line)" value={test.asked} onChangeText={(v) => setTest({ ...test, asked: v })} multiline />
            <Field label="What went well" value={test.went_well} onChangeText={(v) => setTest({ ...test, went_well: v })} multiline style={{ minHeight: 70 }} />
            <Field label="What was hard" value={test.was_hard} onChangeText={(v) => setTest({ ...test, was_hard: v })} multiline style={{ minHeight: 70 }} />
            <Row><Button title="Save and get my lessons" small onPress={addTest} busy={busy === 'test'} disabled={!test.name.trim()} /><Button title="Cancel" small tone="line" onPress={() => setTest(null)} /></Row>
          </>
        ) : (
          <Button title="Describe a test or interview" small tone="soft" style={{ alignSelf: 'flex-start' }}
            onPress={() => setTest({ name: `${a.company || a.title} interview`, kind: 'interview', result: 'waiting', asked: '', went_well: '', was_hard: '' })} />
        )}
      </Card>
    </>
  );

  const storyTab = (
    <>
      <Card title="History">
        {a.events.map((e, index) => (
          <Row key={`${e.at}${index}`} style={{ alignItems: 'flex-start', gap: 12 }}>
            <Text style={s.eventDate}>{niceDate(e.at)}</Text>
            <T.p style={{ flex: 1 }}>{e.text}</T.p>
          </Row>
        ))}
      </Card>
      {job?.description ? <Card title="The advert"><T.p selectable>{job.description}</T.p></Card> : null}
    </>
  );

  const body = { pack: packTab, answers: answersTab, follow: followTab, prepare: prepareTab, story: storyTab }[tab];
  const main = <><Chips options={TABS} value={tab} onChange={setTab} />{body}</>;
  const side = <>{actions}{reviewCard}{notesCard}</>;

  return (
    <View style={{ flex: 1 }}>
      <Header title="Application" onBack={back} />
      <Screen onRefresh={reload}>
        {head}
        {split ? <Split main={main} side={side} /> : <>{actions}{reviewCard}{main}{notesCard}</>}
      </Screen>
    </View>
  );
}

const s = StyleSheet.create({
  title: { fontSize: 19, fontWeight: '800', color: colors.ink },
  arrow: { color: colors.blue, fontWeight: '800' },
  q: { flexDirection: 'row', gap: 10, alignItems: 'flex-start', paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: colors.line },
  testName: { flex: 1, fontSize: 14.5, fontWeight: '700', color: colors.ink },
  eventDate: { width: 84, fontSize: 12, color: colors.muted, fontWeight: '600', marginTop: 2 },
  gateText: { color: colors.navyText, fontSize: 14.5, lineHeight: 21 },
  job: { gap: 2, paddingTop: 8, borderTopWidth: 1, borderTopColor: colors.line },
  jobTitle: { fontSize: 14.5, fontWeight: '700', color: colors.ink },
});
