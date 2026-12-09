"""SQL and PostgreSQL track: queries, joins, grouping, windows, indexes and transactions."""

TRACK = {
    'key': 'sql',
    'name': 'SQL and PostgreSQL',
    'blurb': 'PostgreSQL holds the data of every school in your system, and every data or backend interview asks SQL.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'SELECT, WHERE and ORDER BY',
            'goal': 'Read rows from one table, filter them and sort them.',
            'points': [
                'SELECT picks columns, FROM names the table, WHERE keeps rows, ORDER BY sorts and LIMIT cuts. Ask for the columns you need, not SELECT *.',
                'SQL is worked out in this logical order: FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT. So WHERE cannot use a column alias made in SELECT.',
                'NULL means unknown. Test it with IS NULL or IS NOT NULL. mark = NULL is never true, so it returns no rows.',
                'Use IN for a list, BETWEEN for a range with both ends included, and LIKE for text patterns. ILIKE is the PostgreSQL version that ignores case.',
                'ORDER BY mark DESC sorts high to low. In PostgreSQL, NULLs come last when sorting up and first when sorting down. Write NULLS LAST to choose.',
            ],
            'example': {
                'lang': 'sql',
                'code': '''\
SELECT matricule, name, subject, mark
FROM results
WHERE term = 1
  AND subject IN ('Maths', 'Physics')
  AND mark IS NOT NULL
  AND name ILIKE 'b%'
ORDER BY mark DESC, name
LIMIT 10;''',
                'note': 'The ten best Maths or Physics marks in term 1 for students whose name starts with B or b, missing marks left out, ties sorted by name.',
            },
            'quiz': [
                {'q': 'Which finds students with no phone number recorded (NULL)?',
                 'options': ['WHERE phone = NULL', "WHERE phone = ''", 'WHERE phone IS NULL'],
                 'answer': 2,
                 'why': 'Any comparison with NULL gives unknown, never true. IS NULL is the test for it.'},
                {'q': 'WHERE total > 50 fails when total is an alias made in SELECT. Why?',
                 'options': ['WHERE runs before SELECT, so the alias does not exist yet', 'Aliases must be in quotes', 'WHERE cannot compare numbers'],
                 'answer': 0,
                 'why': 'WHERE is worked out before SELECT. Repeat the expression, or use a subquery.'},
                {'q': 'On whole numbers, which values does BETWEEN 10 AND 15 match?',
                 'options': ['11 to 14', '10 to 15, both ends included', '10 to 14'],
                 'answer': 1,
                 'why': 'BETWEEN includes both ends. It is the same as >= 10 AND <= 15.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Joins and what NULLs mean',
            'goal': 'Combine tables with the right join and read the NULLs it gives.',
            'points': [
                'INNER JOIN keeps only rows that match on both sides. A student with no payment row is not in the result at all.',
                'LEFT JOIN keeps every row of the left table. Where nothing matches, the columns of the right table are NULL.',
                'To find rows with no match, use NOT EXISTS, or LEFT JOIN and WHERE right.id IS NULL. NOT EXISTS is often clearer.',
                'A filter on the right table in WHERE turns a LEFT JOIN back into an inner one, because its NULLs fail the test. Put that filter in the ON clause instead.',
                'If a key repeats on one side, each match makes a row. A student with three payments gives three rows, so check counts and totals after a join.',
            ],
            'example': {
                'lang': 'sql',
                'code': '''\
SELECT s.matricule, s.name, p.amount, p.paid_on
FROM students s
LEFT JOIN payments p
  ON p.student_id = s.id
 AND p.paid_on >= DATE '2026-09-01'
ORDER BY s.name;

SELECT s.matricule, s.name
FROM students s
WHERE NOT EXISTS (
  SELECT 1 FROM payments p WHERE p.student_id = s.id
);''',
                'note': 'The first lists every student with any payment since 1 September, NULL when there is none. The second lists students who never paid.',
            },
            'quiz': [
                {'q': 'students LEFT JOIN payments, then WHERE p.amount > 0. Students with no payment vanish. Why?',
                 'options': ['LEFT JOIN drops rows with no match', 'Their p.amount is NULL, and NULL > 0 is not true', 'amount must be cast to a number'],
                 'answer': 1,
                 'why': 'The WHERE runs after the join and removes the NULL rows. Move the filter into ON to keep them.'},
                {'q': 'After students LEFT JOIN payments, p.id is NULL for one student. What does that mean?',
                 'options': ['No payment row matched that student', 'The payment id was lost', 'The student row is damaged'],
                 'answer': 0,
                 'why': 'A real payment row always has an id. NULL there means the join found no match.'},
                {'q': 'A student has 3 payments. How many rows does students INNER JOIN payments give for that student?',
                 'options': ['1', '3', '4'],
                 'answer': 1,
                 'why': 'Each matching payment makes one row, so the student appears 3 times.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'GROUP BY, HAVING and aggregates',
            'goal': 'Summarise rows by group and filter the groups.',
            'points': [
                'GROUP BY makes one result row per group. As a rule, every other column in SELECT must be in GROUP BY or inside an aggregate: COUNT, SUM, AVG, MIN or MAX.',
                'WHERE filters rows before grouping. HAVING filters groups after it. HAVING AVG(mark) < 10 keeps only the weak classes.',
                'COUNT(*) counts rows. COUNT(phone) counts rows where phone is not NULL. COUNT(DISTINCT student_id) counts each student once.',
                'Aggregates skip NULLs. The AVG of 10, NULL and 14 is 12, not 8. Use COALESCE(mark, 0) only when a missing mark truly means zero.',
                'PostgreSQL counts by condition with FILTER: COUNT(*) FILTER (WHERE mark >= 10). It does the job of SUM(CASE WHEN mark >= 10 THEN 1 ELSE 0 END).',
            ],
            'example': {
                'lang': 'sql',
                'code': '''\
SELECT c.code,
       COUNT(DISTINCT m.student_id)            AS students,
       ROUND(AVG(m.mark)::numeric, 2)          AS average,
       COUNT(*) FILTER (WHERE m.mark >= 10)    AS pass_marks
FROM marks m
JOIN students s ON s.id = m.student_id
JOIN classes c  ON c.id = s.class_id
WHERE m.term = 1
GROUP BY c.code
HAVING AVG(m.mark) < 10
ORDER BY average;''',
                'note': 'For term 1, each class with an average below 10, its number of students, its average and its number of pass marks. ::numeric is there because ROUND with decimal places works on numeric values.',
            },
            'quiz': [
                {'q': 'You want only classes with more than 40 students. Where does COUNT(*) > 40 go?',
                 'options': ['WHERE', 'ORDER BY', 'HAVING'],
                 'answer': 2,
                 'why': 'The count exists only after grouping, and HAVING is the filter that runs after GROUP BY.'},
                {'q': 'A column holds 10, NULL and 14. What does AVG give?',
                 'options': ['8', '12', 'NULL'],
                 'answer': 1,
                 'why': 'AVG skips NULL, so it is (10 + 14) / 2. It would be 8 only if NULL counted as 0.'},
                {'q': 'What is the difference between COUNT(*) and COUNT(phone)?',
                 'options': ['COUNT(phone) skips rows where phone is NULL', 'There is none', 'COUNT(phone) counts each phone once'],
                 'answer': 0,
                 'why': 'COUNT of a column counts only non NULL values. COUNT(DISTINCT phone) would count each phone once.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Window functions: rank, running totals, LAG',
            'goal': 'Compute ranks and running totals while keeping every detail row.',
            'points': [
                'A window function works over related rows but keeps every row, unlike GROUP BY. OVER says which rows: PARTITION BY splits them, ORDER BY orders them.',
                'ROW_NUMBER gives 1, 2, 3 with no ties. RANK gives ties the same number and then skips: 1, 1, 3. DENSE_RANK does not skip: 1, 1, 2.',
                'SUM(amount) OVER (PARTITION BY student_id ORDER BY paid_on) is a running total per student. Rows with the same paid_on are added in together.',
                'LAG(x) reads x from the row before, LEAD(x) from the row after. Use them to compare this term with the last one, or this payment with the one before.',
                'Window functions are not allowed in WHERE. Compute them in a subquery or CTE, then filter: WHERE rn = 1 keeps the top row of each group.',
            ],
            'example': {
                'lang': 'sql',
                'code': '''\
SELECT class_id, matricule, average,
       RANK() OVER (PARTITION BY class_id ORDER BY average DESC) AS position,
       COUNT(*) OVER (PARTITION BY class_id) AS class_size
FROM term_averages
WHERE term = 2;

WITH ordered AS (
  SELECT student_id, paid_on, amount,
         SUM(amount) OVER (PARTITION BY student_id ORDER BY paid_on) AS paid_so_far,
         paid_on - LAG(paid_on) OVER (PARTITION BY student_id ORDER BY paid_on) AS days_since_last,
         ROW_NUMBER() OVER (PARTITION BY student_id ORDER BY paid_on DESC) AS rn
  FROM payments
)
SELECT * FROM ordered WHERE rn = 1;''',
                'note': 'The first gives each student a class position, like 3rd out of 64. The second keeps each student\'s latest payment with the running total and the days since the one before.',
            },
            'quiz': [
                {'q': 'Marks are 18, 18 and 15. What does RANK() give, highest first?',
                 'options': ['1, 2, 3', '1, 1, 2', '1, 1, 3'],
                 'answer': 2,
                 'why': 'RANK gives ties the same number and then skips. DENSE_RANK would give 1, 1, 2.'},
                {'q': 'How is a window function different from GROUP BY?',
                 'options': ['It is always faster', 'It keeps every row and adds the result as a column', 'It can only rank rows'],
                 'answer': 1,
                 'why': 'GROUP BY folds rows into one per group. A window function keeps the detail rows.'},
                {'q': 'You need the latest payment for each student. Which works?',
                 'options': ['A CTE with ROW_NUMBER() ... ORDER BY paid_on DESC AS rn, then WHERE rn = 1', 'WHERE ROW_NUMBER() OVER (...) = 1', 'GROUP BY student_id ORDER BY paid_on DESC'],
                 'answer': 0,
                 'why': 'Window functions cannot go in WHERE, so number the rows first in a CTE, then keep rn = 1.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Indexes, EXPLAIN and transactions',
            'goal': 'Explain how to make a query fast and how a transaction keeps data safe.',
            'points': [
                'An index is a sorted structure, a B-tree by default, that finds rows without reading the whole table. It speeds up reads, but costs space and slows writes a little.',
                'Index what you filter, join and sort on. In an index on (student_id, term), the first column matters most: it serves WHERE student_id = 42, but WHERE term = 2 alone uses it poorly.',
                'EXPLAIN shows the plan. EXPLAIN ANALYZE runs the query and shows real times and row counts. Look for a Seq Scan on a big table and for estimates far from the real rows.',
                'A transaction is all or nothing: BEGIN, the statements, then COMMIT, or ROLLBACK to undo. ACID means Atomic, Consistent, Isolated and Durable.',
                'PostgreSQL uses READ COMMITTED by default: each statement sees data committed before it began. REPEATABLE READ and SERIALIZABLE are stricter and can make you retry.',
            ],
            'example': {
                'lang': 'sql',
                'code': '''\
CREATE INDEX marks_student_term_idx ON marks (student_id, term);

EXPLAIN ANALYZE
SELECT subject, mark
FROM marks
WHERE student_id = 42 AND term = 2;

BEGIN;
INSERT INTO payments (student_id, amount, paid_on)
VALUES (42, 50000, CURRENT_DATE);
UPDATE students SET balance = balance - 50000 WHERE id = 42;
COMMIT;''',
                'note': 'The index serves the filter on student_id and term, and the payment and the balance change are saved together or not at all.',
            },
            'quiz': [
                {'q': 'A query on a 5 million row table is slow, and EXPLAIN shows a Seq Scan for WHERE email = ... What do you try first?',
                 'options': ['Add an index on email', 'Add more RAM', 'Add SELECT DISTINCT'],
                 'answer': 0,
                 'why': 'An index on email lets PostgreSQL go straight to the matching rows instead of reading all of them.'},
                {'q': 'A payment insert and a balance update must both happen or neither. What makes sure of that?',
                 'options': ['An index on balance', 'READ COMMITTED isolation', 'Running both in one transaction'],
                 'answer': 2,
                 'why': 'A transaction is atomic. If anything fails before COMMIT, both changes are rolled back.'},
                {'q': 'There is an index on (student_id, term). Which query can use it best?',
                 'options': ['WHERE term = 2', 'WHERE student_id = 42', 'WHERE mark > 10'],
                 'answer': 1,
                 'why': 'A B-tree index on two columns is sorted by the first column first, so a filter on it can jump to the rows.'},
            ],
        },
    ],
}
