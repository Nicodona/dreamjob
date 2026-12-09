// Pieces shared by the lessons and the practice: code on screen, and the
// "Ask the AI helper" box (the small free model on the server, or Claude).
import { useState } from 'react';
import { Platform, ScrollView, StyleSheet, Text, View } from 'react-native';

import { Button, Card, ErrorBox, errorText, Field, Note, T, Tag } from './components';
import { colors } from './theme';

export const MONO = Platform.select({ web: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', ios: 'Menlo', default: 'monospace' });

// Who wrote a piece of feedback or an answer.
export const BY = {
  ai: 'By Claude',
  claude: 'By Claude',
  local: 'By the AI on your server',
  template: 'Checked against the key points',
};

const LANG = { python: 'Python', sql: 'SQL', bash: 'Terminal', js: 'JavaScript', dax: 'DAX', m: 'Power Query M', yaml: 'YAML', nginx: 'Nginx', caddy: 'Caddyfile', json: 'JSON', text: '' };

export function CodeBlock({ code, lang }) {
  if (!code) return null;
  return (
    <View style={s.code}>
      {LANG[lang] ? <Text style={s.codeLang}>{LANG[lang]}</Text> : null}
      <ScrollView horizontal showsHorizontalScrollIndicator contentContainerStyle={{ flexGrow: 1 }}>
        <Text selectable style={s.codeText}>{code.replace(/\s+$/, '')}</Text>
      </ScrollView>
    </View>
  );
}

export function AskBox({ ask, ai, about }) {
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const [answers, setAnswers] = useState([]);
  const on = ai && (ai.claude || ai.local);

  const send = async () => {
    setBusy(true); setProblem('');
    try {
      const got = await ask(question.trim());
      setAnswers([{ q: question.trim(), a: got.answer, by: got.by }, ...answers]);
      setQuestion('');
    } catch (e) { setProblem(errorText(e)); }
    setBusy(false);
  };

  return (
    <Card title="Ask the AI helper" right={on ? <Tag label={ai.local ? 'Free, on your server' : 'Claude'} tone="plain" /> : null}>
      {on ? (
        <>
          <T.small>Ask anything about {about}: a word you do not know, why something works, or how you would say it in an interview.</T.small>
          <Field value={question} onChangeText={setQuestion} multiline style={{ minHeight: 70 }} maxLength={600}
            placeholder="For example: when would I use this at work?" />
          <ErrorBox text={problem} />
          <Button title="Ask" tone="navy" small onPress={send} busy={busy} disabled={question.trim().length < 5}
            style={{ alignSelf: 'flex-start' }} />
          {busy ? <T.small>The helper is thinking. The small model on your server takes about a minute.</T.small> : null}
          {answers.map((item, i) => (
            <View key={`${i}-${item.q}`} style={s.answer}>
              <Text style={s.q}>{item.q}</Text>
              <T.p selectable>{item.a}</T.p>
              <Tag label={BY[item.by] || BY.local} tone="plain" />
            </View>
          ))}
          {answers.length ? <Note tone="blue" text="The helper can be wrong. If an answer does not match the lesson, trust the lesson." /> : null}
        </>
      ) : <T.small>No AI helper is switched on for this app yet.</T.small>}
    </Card>
  );
}

const s = StyleSheet.create({
  code: { backgroundColor: colors.navyDeep, borderRadius: 12, padding: 12, gap: 6 },
  codeLang: { color: colors.gold, fontSize: 11, fontWeight: '700', letterSpacing: 1, textTransform: 'uppercase' },
  codeText: { color: '#E8EEF7', fontFamily: MONO, fontSize: 13, lineHeight: 19 },
  answer: { gap: 6, paddingTop: 10, borderTopWidth: 1, borderTopColor: colors.line },
  q: { fontSize: 14, fontWeight: '700', color: colors.ink },
});
