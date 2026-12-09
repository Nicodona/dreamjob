"""React track: the front end of his school system."""

TRACK = {
    'key': 'react',
    'name': 'React',
    'blurb': 'The front end of your school system is a React app, and full stack and front end interviews test these ideas.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Components, JSX and props',
            'goal': 'Build a screen from small components and pass data down with props.',
            'points': [
                'A component is a function that returns JSX, the HTML like syntax that React turns into elements. Its name starts with a capital letter.',
                'Props are the inputs of a component, passed like attributes: <StudentCard name="Ngum" average={14.5} />. A component must never change its own props.',
                'JSX is JavaScript. Put expressions in braces, write className instead of class, and return one parent element. A fragment, <>...</>, works as that parent.',
                'Show something on a condition with && or a ternary: {isLate && <Badge />}. Careful: {count && <List />} shows 0 when count is 0. Write count > 0 && instead.',
                'Keep components small and pure: the same props give the same output. That makes them easy to test and to reuse.',
            ],
            'example': {
                'lang': 'js',
                'code': '''\
function StudentCard({ name, average, isLate = false }) {
  return (
    <div className="card">
      <h3>{name}</h3>
      <p>Average: {average.toFixed(2)} / 20</p>
      {isLate && <span className="badge">Fees late</span>}
    </div>
  );
}

export default function ClassList() {
  return (
    <>
      <StudentCard name="Ngum" average={14.5} />
      <StudentCard name="Bih" average={9.25} isLate />
    </>
  );
}''',
                'note': 'Props arrive as one object that we unpack, isLate defaults to false, and the badge shows only when it is true.',
            },
            'quiz': [
                {'q': 'A child needs to change a value it got as a prop. What is the React way?',
                 'options': ['Change the prop directly', 'Copy it into a global variable', 'The parent passes down a function, and the child calls it'],
                 'answer': 2,
                 'why': 'Data flows down as props and changes flow up through callbacks. The parent owns the value.'},
                {'q': '{items.length && <List />} shows a 0 on the page when the list is empty. Why?',
                 'options': ['0 && <List /> gives 0, and React renders the number 0', 'It is a React bug', 'length is a string'],
                 'answer': 0,
                 'why': 'React skips false, null and undefined, but it shows numbers. Use items.length > 0 && <List />.'},
                {'q': 'Why must a component name start with a capital letter?',
                 'options': ['It is only a style rule', 'JSX treats lowercase tags as HTML elements like div', 'Capital names render faster'],
                 'answer': 1,
                 'why': 'JSX turns <div> into an HTML element and <StudentCard> into your component.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'State with useState and lifting state up',
            'goal': 'Keep changing data in state and share it by moving it up to the parent.',
            'points': [
                'State is data that changes and should update the screen: const [count, setCount] = useState(0). Calling the setter makes React render again with the new value.',
                'Never change state in place. For objects and arrays make a new copy: setForm({ ...form, name }) or setList([...list, item]). React compares by reference.',
                'During one event, count keeps its old value until the next render. When the new value depends on the old one, pass a function: setCount(c => c + 1).',
                'When two components need the same data, lift the state up to their closest common parent. Pass the value down as a prop, with a function to change it.',
                'Do not store what you can compute. A filtered list can be worked out during render from the list and the search text.',
            ],
            'example': {
                'lang': 'js',
                'code': '''\
import { useState } from 'react';

function SearchBox({ value, onChange }) {
  return <input value={value} onChange={e => onChange(e.target.value)} />;
}

export default function Students({ students }) {
  const [query, setQuery] = useState('');
  const shown = students.filter(s =>
    s.name.toLowerCase().includes(query.toLowerCase()));
  return (
    <>
      <SearchBox value={query} onChange={setQuery} />
      <p>{shown.length} of {students.length} students</p>
      <ul>{shown.map(s => <li key={s.id}>{s.name}</li>)}</ul>
    </>
  );
}''',
                'note': 'The parent owns query, the search box only reports changes, and the filtered list is computed on each render, not stored.',
            },
            'quiz': [
                {'q': 'setCount(count + 1) is called three times in one click. By how much does count go up?',
                 'options': ['By 3', 'By 1', 'It changes at random'],
                 'answer': 1,
                 'why': 'All three calls read the same old count. setCount(c => c + 1) three times would add 3.'},
                {'q': 'Two sibling components need the same selected class. Where should that state live?',
                 'options': ['In their closest common parent', 'In both siblings, kept in step with useEffect', 'In a global variable'],
                 'answer': 0,
                 'why': 'One owner above both keeps one source of truth and passes it down as props.'},
                {'q': 'Why does list.push(item) and then setList(list) not update the screen?',
                 'options': ['push is too slow', 'setList only takes a function', 'It is the same array object, so React sees no change'],
                 'answer': 2,
                 'why': 'React checks if the new state is a different object. Make a new array: setList([...list, item]).'},
            ],
        },
        {
            'level': 'Working',
            'title': 'useEffect: dependencies, cleanup and fetching',
            'goal': 'Use effects to sync with things outside React, without loops or stale data.',
            'points': [
                'useEffect runs after React updates the screen. Use it to sync with things outside React: a fetch, a timer, a subscription, the page title.',
                'The dependency array says when it runs again: [] only after the first render, [id] when id changes, no array after every render. List every value the effect uses.',
                'Return a cleanup function to undo the effect: clear a timer, close a socket, cancel an old fetch. React runs it before the next run and when the component goes away.',
                'Setting state inside an effect that depends on that same state, with no condition, makes an endless loop. If a value can be computed during render, do not use an effect.',
                'In development, Strict Mode runs each effect, its cleanup, then the effect again, to show a missing cleanup. In bigger apps, a library like TanStack Query handles caching and retries.',
            ],
            'example': {
                'lang': 'js',
                'code': '''\
import { useEffect, useState } from 'react';

export default function StudentMarks({ studentId }) {
  const [marks, setMarks] = useState([]);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`/api/students/${studentId}/marks/`, { signal: controller.signal })
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setMarks)
      .catch(e => { if (e.name !== 'AbortError') console.error(e); });
    return () => controller.abort();
  }, [studentId]);

  return <ul>{marks.map(m => <li key={m.id}>{m.subject}: {m.mark}</li>)}</ul>;
}''',
                'note': 'The effect runs again when studentId changes, and the cleanup cancels the old request so a slow answer cannot overwrite the new one.',
            },
            'quiz': [
                {'q': 'An effect has no dependency array at all. When does it run?',
                 'options': ['Once, after the first render', 'After every render', 'Only when props change'],
                 'answer': 1,
                 'why': 'With no array React runs it after every render. An empty array [] means only after the first.'},
                {'q': 'Why return () => controller.abort() from a fetch effect?',
                 'options': ['React needs every effect to return something', 'It makes the fetch faster', 'So an old request cannot set state after the id changed or the component left'],
                 'answer': 2,
                 'why': 'The cleanup runs before the next effect and on unmount, so the old answer is dropped.'},
                {'q': 'You show a full name made from first and last name. Do you need useEffect and state for it?',
                 'options': ['No, compute it during render', 'Yes, derived values must be stored', 'Yes, but only with useMemo'],
                 'answer': 0,
                 'why': 'A value computed from props or state needs no effect. Storing it adds an extra render and can go stale.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Lists, keys and controlled forms',
            'goal': 'Render lists that update correctly, and build forms that React controls.',
            'points': [
                'Render a list with map and give each item a stable, unique key, like the database id: key={s.id}. React uses keys to match items between renders.',
                'Do not use the array index as key when items can be added, removed or sorted. React can then mix up rows, like typed text staying on the wrong student.',
                'A controlled input takes its value from state and reports each change with onChange. State is the one source of truth, so you can check the value as the user types.',
                'In onSubmit, call e.preventDefault() to stop the page reload, then check and send. Disable the button while sending, so one click makes one request.',
                'For many fields, keep one state object and update by name: setForm({ ...form, [e.target.name]: e.target.value }).',
            ],
            'example': {
                'lang': 'js',
                'code': '''\
import { useState } from 'react';
export default function MarkForm({ onSave }) {
  const [form, setForm] = useState({ matricule: '', mark: '' });
  const mark = Number(form.mark);
  const ok = form.mark !== '' && mark >= 0 && mark <= 20;
  const change = e => setForm({ ...form, [e.target.name]: e.target.value });
  const submit = e => {
    e.preventDefault();
    if (ok) onSave({ matricule: form.matricule, mark });
  };
  return (
    <form onSubmit={submit}>
      <input name="matricule" value={form.matricule} onChange={change} />
      <input name="mark" value={form.mark} onChange={change} className={form.mark && !ok ? 'error' : ''} />
      <button disabled={!ok}>Save</button>
    </form>
  );
}''',
                'note': 'Both inputs are controlled by one state object, and a mark outside 0 to 20 turns the field red and disables Save.',
            },
            'quiz': [
                {'q': 'Rows use key={index}. After you sort the list, typed text stays on the wrong row. Why?',
                 'options': ['Sorting is not allowed in React', 'Inputs cannot be inside lists', 'The keys follow positions, so React matches rows by position, not by student'],
                 'answer': 2,
                 'why': 'React keeps state by key. With index keys, row 0 keeps its state even when a new student moves there.'},
                {'q': 'What makes an input controlled?',
                 'options': ['Its value comes from state and onChange updates that state', 'It has a name attribute', 'It sits inside a form'],
                 'answer': 0,
                 'why': 'React owns the value, so what you see is always what is in state.'},
                {'q': 'Why call e.preventDefault() in onSubmit?',
                 'options': ['To check the fields', 'To stop the browser from reloading the page', 'To clear the inputs'],
                 'answer': 1,
                 'why': 'A form submit reloads the page by default. In a single page app you send the data with fetch.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Re-renders, memo, context and the virtual DOM',
            'goal': 'Explain how React updates the screen, and when and how to optimise.',
            'points': [
                'A component renders again when its state changes, when its parent renders again, or when a context it reads changes. A render is a function call, not a page redraw.',
                'Virtual DOM in plain words: React builds a light copy of what the screen should be, compares it with the last one, and changes only the parts of the real page that differ.',
                'React.memo skips a child render when every prop is the same (checked with Object.is). useMemo keeps a computed value and useCallback keeps a function between renders.',
                'Measure first with the React DevTools Profiler, and memo only what is slow. A new object or arrow function in props on every render defeats memo; useMemo and useCallback fix that.',
                'Context passes a value deep down without props at every level: the logged in user, the theme, the language. Every reader renders again when it changes, so keep fast changing data out.',
            ],
            'example': {
                'lang': 'js',
                'code': '''\
import { memo, useCallback, useMemo, useState } from 'react';
const byName = list => [...list].sort((a, b) => a.name.localeCompare(b.name));

const Row = memo(function Row({ student, onPick }) {
  return <li onClick={() => onPick(student.id)}>{student.name}</li>;
});

export default function ClassPage({ students }) {
  const [picked, setPicked] = useState(null);
  const sorted = useMemo(() => byName(students), [students]);
  const onPick = useCallback(id => setPicked(p => (p === id ? null : id)), []);
  return (
    <>
      <p>Picked: {picked ?? 'none'}</p>
      <ul>{sorted.map(s => <Row key={s.id} student={s} onPick={onPick} />)}</ul>
    </>
  );
}''',
                'note': 'A click changes picked and ClassPage renders again, but each Row skips its render because student and onPick are the same objects as before.',
            },
            'quiz': [
                {'q': 'A component renders again. What does React do to the real page?',
                 'options': ['Rebuilds the whole page', 'Compares the new output with the last one and changes only what differs', 'Reloads the page from the server'],
                 'answer': 1,
                 'why': 'This compare step is called reconciliation. Only the changed parts of the DOM are touched.'},
                {'q': 'You pass onClick={() => save(id)} to a child wrapped in memo. Why does it still render every time?',
                 'options': ['A new function is made on every render, so the prop is never the same', 'memo does not work with functions', 'onClick is a special prop that memo ignores'],
                 'answer': 0,
                 'why': 'memo compares props by reference. useCallback keeps the same function between renders.'},
                {'q': 'Which is a good use of context?',
                 'options': ['A text field value that changes on every key press', 'Passing a prop one level down', 'The logged in user, read by many components'],
                 'answer': 2,
                 'why': 'Context fits values many components read and that change rarely. Fast changes would make every reader render.'},
            ],
        },
    ],
}
