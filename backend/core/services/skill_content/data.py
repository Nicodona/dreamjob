"""Data analysis track: pandas, cleaning, statistics and explaining a number."""

TRACK = {
    'key': 'data',
    'name': 'Data analysis',
    'blurb': 'Data analyst and data engineer interviews test pandas, basic statistics and how you explain a number.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'pandas DataFrames: select and filter',
            'goal': 'Load a table, pick columns and rows, and know loc from iloc.',
            'points': [
                'A DataFrame is a table: rows, named columns, and an index that labels the rows. Each column is a Series with one data type.',
                'df["mark"] gives one column as a Series. df[["name", "mark"]], with a list inside, gives a DataFrame with those columns.',
                'Filter rows with a condition: df[df["mark"] >= 10]. Join conditions with & (and) or | (or), and put each one in parentheses.',
                'loc picks by label: df.loc[row_label, "mark"]. iloc picks by position: df.iloc[0:5]. A loc slice includes its end label; an iloc slice stops before its end.',
                'Look before you work: df.head(), df.shape, df.dtypes, df.info() and df.describe() tell you the size, the types and the ranges.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import pandas as pd

df = pd.DataFrame({
    'matricule': ['S01', 'S02', 'S03', 'S04'],
    'form': ['F1', 'F1', 'F2', 'F2'],
    'mark': [14.0, 8.5, 17.0, 11.0],
})
print(df.shape)                                        # (4, 3)
print(df[df['mark'] >= 10]['matricule'].tolist())      # ['S01', 'S03', 'S04']
print(df[(df['form'] == 'F2') & (df['mark'] > 12)])    # only S03
print(df.loc[1, 'mark'])                               # 8.5, row label 1
print(df.iloc[0, 0])                                   # S01, first row, first column
print(len(df.loc[0:2]), len(df.iloc[0:2]))             # 3 2

df = df.set_index('matricule')
print(df.loc['S03', 'mark'])                           # 17.0''',
                'note': 'A True or False mask filters rows, loc reads by label (later the matricule) and iloc by position.',
            },
            'quiz': [
                {'q': 'df has the default index 0 to 9. How many rows does df.loc[0:3] return?',
                 'options': ['3', '4', 'An error'],
                 'answer': 1,
                 'why': 'loc slices by label and includes the end label, so rows 0, 1, 2 and 3. df.iloc[0:3] would give 3 rows.'},
                {'q': 'Which filter is written correctly?',
                 'options': ['df[df.mark > 10 and df.form == "F1"]', 'df[df.mark > 10 & df.form == "F1"]', 'df[(df.mark > 10) & (df.form == "F1")]'],
                 'answer': 2,
                 'why': 'pandas needs & for row by row "and". The parentheses are needed because & is applied before > and ==.'},
                {'q': 'What is the difference between df["mark"] and df[["mark"]]?',
                 'options': ['The first is a Series, the second is a DataFrame with one column', 'There is no difference', 'The first is sorted, the second is not'],
                 'answer': 0,
                 'why': 'One name gives a Series. A list of names, even a list of one, gives a DataFrame.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Cleaning: missing values, types, duplicates, dates',
            'goal': 'Turn a raw export into a table you can trust, and say what you changed.',
            'points': [
                'Count missing values first: df.isna().sum(). Then decide per column: drop the row, fill a value, or keep it missing. Write down why.',
                'Fix types early. pd.to_numeric(col, errors="coerce") turns bad text into NaN so you can count it. Marks stored as text sort "9" after "14".',
                'Find duplicates on the real key, not the whole row: df.duplicated(subset=["record_id"]). Look at them before you drop them.',
                'Parse dates with pd.to_datetime and give format= when you know it, like "%d/%m/%Y". A wrong guess can swap the day and the month.',
                'Log the row count before and after each step. In a research pipeline that log is how you show that no record was lost on the way.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import pandas as pd

raw = pd.DataFrame({
    'record_id': ['101', '102', '102', '103'],
    'weight_kg': ['54', 'n/a', 'n/a', '61.5'],
    'visit': ['03/02/2026', '15/02/2026', '15/02/2026', 'unknown'],
})
print('rows in', len(raw))                             # rows in 4
df = raw.drop_duplicates(subset=['record_id'])
df = df.assign(
    weight_kg=pd.to_numeric(df['weight_kg'], errors='coerce'),
    visit=pd.to_datetime(df['visit'], format='%d/%m/%Y', errors='coerce'),
)
print('rows out', len(df))                             # rows out 3
print(df.isna().sum().to_dict())   # {'record_id': 0, 'weight_kg': 1, 'visit': 1}
print(df['weight_kg'].mean())                          # 57.75, NaN is skipped
print(df['visit'].iloc[0].day)                         # 3, read as 3 February''',
                'note': 'Duplicates go by the key, bad numbers and dates become NaN and NaT so they can be counted, and the row counts are logged.',
            },
            'quiz': [
                {'q': 'A weight column holds "n/a" in some rows. What does pd.to_numeric(col, errors="coerce") do with it?',
                 'options': ['Raises an error', 'Turns it into 0', 'Turns it into NaN'],
                 'answer': 2,
                 'why': 'coerce turns any value it cannot read as a number into NaN, so you can count and handle it.'},
                {'q': 'Why look for duplicates on record_id and not on the whole row?',
                 'options': ['The same record can come twice with one field changed', 'It runs faster', 'drop_duplicates only works with a subset'],
                 'answer': 0,
                 'why': 'A whole row match misses near copies. The key says what one record is.'},
                {'q': 'Dates come as 03/02/2026 and mean 3 February. What is the safe way to read them?',
                 'options': ['pd.to_datetime(col) and trust its guess', 'pd.to_datetime(col, format="%d/%m/%Y")', 'Keep them as text'],
                 'answer': 1,
                 'why': 'With the format given, pandas cannot read the day as the month. As text you cannot sort or subtract dates.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'groupby, merge and pivot_table',
            'goal': 'Summarise by group, join two tables, and reshape data for a report.',
            'points': [
                'groupby splits the rows into groups, applies a function, and joins the results. df.groupby("form")["mark"].mean() gives the average mark per form.',
                'Use agg for several results with clear names: df.groupby("form").agg(students=("matricule", "nunique"), average=("mark", "mean")).',
                'merge joins two tables like SQL. how="left" keeps every row of the left table. validate="many_to_one" raises an error if the right key repeats and would add rows.',
                'pivot_table turns long data into a wide report: one row per student, one column per subject. Set aggfunc so repeated pairs are handled on purpose.',
                'polars does the same work with group_by, join and pivot. It is often faster on big files because it uses all CPU cores and can plan a lazy query.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import pandas as pd

marks = pd.DataFrame({
    'matricule': ['S01', 'S01', 'S02', 'S02', 'S03'],
    'subject': ['Maths', 'English', 'Maths', 'English', 'Maths'],
    'mark': [14, 12, 8, 11, 17],
})
students = pd.DataFrame({'matricule': ['S01', 'S02', 'S03'], 'form': ['F1', 'F1', 'F2']})

df = marks.merge(students, on='matricule', how='left', validate='many_to_one')
print(len(df))                                         # 5, no rows added
print(df.groupby('form')['mark'].mean().to_dict())     # {'F1': 11.25, 'F2': 17.0}
print(df.groupby('form').agg(students=('matricule', 'nunique'), top=('mark', 'max')))
wide = df.pivot_table(index='matricule', columns='subject', values='mark', aggfunc='mean')
print(wide)                                            # S03 has NaN for English''',
                'note': 'The merge keeps all 5 mark rows and checks each student is there once on the right, and the pivot shows S03 has no English mark.',
            },
            'quiz': [
                {'q': 'After a left merge the table has more rows than the left table had. What is the likely cause?',
                 'options': ['The right table has repeated keys', 'Some keys found no match', 'A left merge always adds rows'],
                 'answer': 0,
                 'why': 'Each left row is copied once per matching right row. A key with no match still gives one row, with NaN.'},
                {'q': 'What does df.groupby("school")["fee"].sum() return?',
                 'options': ['One total for the whole table', 'One total for each school', 'The fee column sorted by school'],
                 'answer': 1,
                 'why': 'groupby makes one group per school, and sum runs inside each group.'},
                {'q': 'You need one row per student and one column per subject. Which tool fits?',
                 'options': ['merge', 'drop_duplicates', 'pivot_table', 'groupby with sum'],
                 'answer': 2,
                 'why': 'pivot_table moves the subject values into columns. groupby alone keeps the data long.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Statistics an analyst must explain',
            'goal': 'Explain the basic numbers clearly and know when each one misleads.',
            'points': [
                'The mean is pulled by extreme values. The median, the middle value, is not. For fees or salaries, where a few values are very large, give the median or both.',
                'Variance is the average squared distance from the mean. The standard deviation is its square root, in the same unit as the data. A small one means values sit close to the mean.',
                'A percentile is the value below which that share of the data falls. The 90th percentile of marks is the mark that 90% of students are at or below. Quartiles are the 25th, 50th and 75th.',
                'Correlation, from -1 to 1, says how two things move together. It is not causation: a third thing, like distance from school, can drive both attendance and marks.',
                'An outlier sits far from the rest. A common rule flags values more than 1.5 times the IQR (Q3 minus Q1) below Q1 or above Q3. Check if it is an error before you remove it.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import pandas as pd

fees = pd.Series([25000, 30000, 30000, 35000, 40000, 400000])
print(round(fees.mean(), 2))          # 93333.33, pulled up by one value
print(fees.median())                  # 32500.0
print(round(fees.std()))              # 150322, pandas divides by n - 1

q1, q3 = fees.quantile(0.25), fees.quantile(0.75)
iqr = q3 - q1
print(fees[fees > q3 + 1.5 * iqr].tolist())   # [400000], flagged for a check

attendance = pd.Series([60, 70, 80, 90, 95])
marks = pd.Series([9, 11, 12, 15, 16])
print(round(attendance.corr(marks), 2))   # 0.99, strong, but not proof of cause''',
                'note': 'One large fee lifts the mean far above the median and the IQR rule flags it, and a strong correlation still says nothing about cause.',
            },
            'quiz': [
                {'q': 'Most salaries in a team are near 300,000 FCFA and one is 3,000,000. Which number best shows a typical salary?',
                 'options': ['The mean', 'The maximum', 'The median'],
                 'answer': 2,
                 'why': 'The one large salary pulls the mean up. The median stays with the middle of the team.'},
                {'q': 'Two columns have a correlation of 0.8. What can you say?',
                 'options': ['They tend to rise together', 'One causes the other', '80% of their values are equal'],
                 'answer': 0,
                 'why': 'Correlation only measures how they move together. Cause needs an experiment or a strong design.'},
                {'q': 'You find a patient weight of 450 kg. What do you do first?',
                 'options': ['Delete the row', 'Check the source to see if it is an entry error', 'Replace it with the mean'],
                 'answer': 1,
                 'why': 'An outlier can be a typo or a real case. Check it, then fix or flag it and record what you did.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Charts, data quality and "the number looks wrong"',
            'goal': 'Choose the right chart, check data quality, and answer calmly when a number is questioned.',
            'points': [
                'Pick the chart from the question. Change over time: line. Compare groups: bar, sorted. Two measures: scatter. Spread: histogram or box plot. Use a pie only for a few parts of one whole.',
                'Check quality on the way in: row counts, missing values, duplicates on the key, valid ranges (no mark above 20), and totals that match the source system.',
                'When someone says a number looks wrong, thank them and ask what they expected and why. Then trace it: the filter, the date range, the definition and the joins, before the raw data.',
                'Most wrong numbers come from a different definition (active students or all students?), a join that doubled rows, a date cut off, or data that was not refreshed.',
                'Lead with the answer, then the evidence, then the action. One chart, one message, and a title that states the finding, for example "Form 2 attendance fell in March".',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import pandas as pd

students = pd.DataFrame({'matricule': ['S01', 'S02', 'S03'], 'fee': [50000, 50000, 50000]})
guardians = pd.DataFrame({'matricule': ['S01', 'S02', 'S02', 'S03'],
                          'guardian': ['Mother', 'Mother', 'Father', 'Aunt']})

df = students.merge(guardians, on='matricule', how='left')
print(students['fee'].sum(), df['fee'].sum())   # 150000 200000, S02 counted twice

checks = {
    'rows before and after': (len(students), len(df)),
    'repeated keys': int(df['matricule'].duplicated().sum()),
    'missing fees': int(df['fee'].isna().sum()),
}
print(checks)   # {'rows before and after': (3, 4), 'repeated keys': 1, 'missing fees': 0}''',
                'note': 'A second guardian for S02 doubled its row, so the fee total grew from 150,000 to 200,000, and the checks show why at once.',
            },
            'quiz': [
                {'q': 'You want to show enrolment for each month of the year. Which chart fits best?',
                 'options': ['Pie chart', 'Line chart', 'Scatter plot'],
                 'answer': 1,
                 'why': 'A line shows change over time. A pie with twelve slices hides the trend.'},
                {'q': 'A manager says the fee total on your dashboard is higher than the bank statement. What do you do first?',
                 'options': ['Ask which period and accounts they compared, then trace your calculation', 'Change the dashboard to match the bank', 'Explain that the dashboard is right'],
                 'answer': 0,
                 'why': 'First agree on what is being compared. Then trace filters, dates and joins to find the gap.'},
                {'q': 'After a join, a total is larger than in the source system. What is the most likely cause?',
                 'options': ['Rounding', 'Missing values', 'Some rows matched more than once'],
                 'answer': 2,
                 'why': 'A repeated key on one side copies rows, so their amounts are added twice.'},
            ],
        },
    ],
}
