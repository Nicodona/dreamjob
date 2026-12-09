"""Power BI: the parts, Power Query, the model, DAX, then interview answers."""
from textwrap import dedent


def _code(text):
    return dedent(text).strip('\n')


TRACK = {
    'key': 'powerbi',
    'name': 'Power BI',
    'blurb': 'You build Power BI dashboards with Power Query and DAX for the research team, and data analyst interviews ask you to explain exactly that.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'The parts of Power BI and how they fit',
            'goal': 'Name each part of Power BI and follow your data from the source to the screen.',
            'points': [
                'Power BI Desktop is the free Windows app where you build. You get data, shape it, '
                'model it and draw the report. The file is a .pbix.',
                'Power Query is the shaping step. It connects to sources like CSV, Excel, PostgreSQL '
                'or a web API and cleans the data before it loads.',
                'The model holds the loaded tables, the relationships between them and the DAX '
                'measures. A report is pages of visuals that read from the model.',
                'The Power BI Service (app.powerbi.com) is where you publish and share, in workspaces '
                'and apps. There the model is called a semantic model; it used to be called a dataset.',
                'Refresh reloads data from the source on a schedule. Cloud sources refresh directly. '
                'A file on a laptop or a database on a private network needs an on-premises data gateway.',
            ],
            'example': {
                'lang': 'm',
                'code': _code(r'''
                    let
                        Source = Csv.Document(File.Contents("C:\data\redcap_export.csv"), [Delimiter = ",", Encoding = 65001]),
                        Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
                        Typed = Table.TransformColumnTypes(Headers, {{"record_id", type text}, {"visit_date", type date}})
                    in
                        Typed
                '''),
                'note': ('Loading a CSV writes applied steps like these three; the file sits on a laptop, '
                         'so a scheduled refresh in the Service would need a gateway.'),
            },
            'quiz': [
                {'q': ('Your report reads PostgreSQL on a server inside a private network. '
                       'What does scheduled refresh in the Service need?'),
                 'options': ['Power BI Desktop left open on your laptop',
                             'An on-premises data gateway that can reach the server',
                             'A new .pbix file published each day',
                             'Nothing, the Service reaches it directly'],
                 'answer': 1,
                 'why': ('The Service runs in the cloud and cannot see a private network. '
                         'The gateway takes its queries to the source and sends the data back.')},
                {'q': 'Where do relationships and DAX measures live?',
                 'options': ['In the Power Query steps',
                             'In each visual on the page',
                             'In the model'],
                 'answer': 2,
                 'why': ('Power Query shapes tables before they load. The model holds the loaded tables, '
                         'how they link, and the measures every visual can use.')},
                {'q': 'A date column loads as text, so a chart sorts "10/01" before "2/01". Where is the best fix?',
                 'options': ['In Power Query: set the column type to Date',
                             'In the visual: sort by another column',
                             'In the Service after you publish',
                             'In a DAX measure'],
                 'answer': 0,
                 'why': ('Fix the type before the data loads. Once it is a real date, sorting, '
                         'filters and time intelligence all work.')},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Power Query and M: clean, shape and fold',
            'goal': 'Clean a raw export with Power Query and explain query folding in plain words.',
            'points': [
                'Power Query saves each change you make as an applied step. The steps are written in '
                'a language called M. Home > Advanced Editor shows the whole query.',
                'Common steps: remove columns, filter rows, set data types, replace values, split a '
                'column, unpivot (columns to rows), merge (a join) and append (stack tables).',
                'Set data types on purpose. A number stored as text will not sum, and a date stored '
                'as text will not sort or work with time intelligence.',
                'Query folding: Power Query turns your steps into one query the source runs, like a '
                'SQL SELECT with a WHERE. The database does the work and less data travels.',
                'Databases fold; CSV and Excel files do not. A step that cannot fold stops folding for '
                'the steps after it. If View Native Query is greyed out on a step, it probably does not fold.',
            ],
            'example': {
                'lang': 'm',
                'code': _code('''
                    let
                        Source = PostgreSQL.Database("db.example.org", "school"),
                        Students = Source{[Schema = "public", Item = "students"]}[Data],
                        Kept = Table.SelectColumns(Students, {"id", "full_name", "class_code", "status"}),
                        Active = Table.SelectRows(Kept, each [status] = "active"),
                        Sorted = Table.Sort(Active, {{"class_code", Order.Ascending}})
                    in
                        Sorted
                '''),
                'note': ('Picking columns, filtering and sorting fold into one SELECT with WHERE and '
                         'ORDER BY that PostgreSQL runs, so only active students travel.'),
            },
            'quiz': [
                {'q': ('A query reads 2 million rows from PostgreSQL and keeps 5,000 after a filter step. '
                       'Why does folding matter here?'),
                 'options': ['It compresses the .pbix file',
                             'It lets you skip setting data types',
                             'It keeps a copy of the rows in the gateway',
                             'The database filters first, so only 5,000 rows travel'],
                 'answer': 3,
                 'why': ('With folding the filter becomes a WHERE clause the database runs. '
                         'Without it, Power BI pulls every row and filters them itself.')},
                {'q': ('A REDCap export has one column per visit: weight_v1, weight_v2, weight_v3. '
                       'You want one row per patient per visit. Which step?'),
                 'options': ['Merge queries', 'Unpivot columns', 'Append queries', 'Split column'],
                 'answer': 1,
                 'why': ('Unpivot turns many columns into rows of attribute and value. '
                         'Then each visit is its own row.')},
                {'q': 'Which source can NOT fold your Power Query steps?',
                 'options': ['A CSV file', 'A SQL Server table', 'A PostgreSQL view'],
                 'answer': 0,
                 'why': ('A CSV file cannot run a query. Power Query reads the whole file '
                         'and does every step itself.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'Data modelling: star schema and relationships',
            'goal': 'Design a star schema with a date table and explain how filters flow between tables.',
            'points': [
                'A fact table holds events or measurements, one row each: a visit, a lab result, a '
                'payment. It has keys and numbers. Dimension tables describe them: patient, site, date.',
                'A star schema puts the fact table in the middle with the dimensions around it. Each '
                'dimension links to the fact with a one to many relationship. DAX is simplest and fastest on it.',
                'Filters flow from the one side to the many side. Picking a site filters its visits, '
                'but filtering visits does not filter sites. Use both directions only when you must.',
                'Add a date table with one row per day and no gaps, and mark it as the date table. '
                'Time intelligence functions like TOTALYTD expect a full calendar like this.',
                'Avoid one huge flat table and many to many links when you can. They make measures '
                'harder to get right and the model slower.',
            ],
            'example': {
                'lang': 'dax',
                'code': _code('''
                    Dates =
                    ADDCOLUMNS (
                        CALENDAR ( DATE ( 2020, 1, 1 ), DATE ( 2026, 12, 31 ) ),
                        "Year", YEAR ( [Date] ),
                        "Month Number", MONTH ( [Date] ),
                        "Month", FORMAT ( [Date], "mmm yyyy" ),
                        "Quarter", "Q" & ROUNDUP ( MONTH ( [Date] ) / 3, 0 )
                    )
                '''),
                'note': ('A calculated date table, one row per day; link Dates[Date] to the visit date, '
                         'then use Mark as date table.'),
            },
            'quiz': [
                {'q': 'In a TB study model, which table is the fact table?',
                 'options': ['Patients, one row per patient',
                             'Sites, one row per clinic',
                             'Visits, one row per visit with its lab results',
                             'Dates, one row per day'],
                 'answer': 2,
                 'why': ('Facts are the events you count and sum. Each visit is an event; '
                         'patients, sites and dates describe it.')},
                {'q': ('Sites to Visits is one to many with a single direction filter. '
                       'A slicer on Sites picks one clinic. What happens?'),
                 'options': ['Visits keeps only that clinic\'s visits',
                             'Nothing, filters only flow from Visits to Sites',
                             'Both tables still show every row'],
                 'answer': 0,
                 'why': ('Filters flow from the one side to the many side. '
                         'Picking a site keeps only the visits linked to it.')},
                {'q': 'Why build your own date table instead of using the visit date column?',
                 'options': ['It makes the file smaller',
                             'Time intelligence needs a full calendar with no missing days',
                             'Power BI cannot show dates without it'],
                 'answer': 1,
                 'why': ('The visit column has gaps on days with no visits. Functions like '
                         'SAMEPERIODLASTYEAR expect every day of each year.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'DAX: measures, CALCULATE and time intelligence',
            'goal': 'Write measures that react to filters and explain filter context, CALCULATE and SUMX.',
            'points': [
                'A calculated column is worked out once per row at refresh and stored. A measure is '
                'worked out when a visual asks, for whatever is selected. Use measures for totals and ratios.',
                'Filter context is every filter on a cell: slicers, the rows and columns of the visual, '
                'page filters. The same measure gives a different number in each cell because of it.',
                'CALCULATE runs an expression under changed filters. A filter like Sites[Region] = '
                '"North West" replaces any filter on that column and keeps the others.',
                'SUM adds one column. SUMX goes over a table row by row, works out an expression on each '
                'row, then adds the results. Use it for things like quantity times price.',
                'Time intelligence uses the date table: TOTALYTD gives year to date, and '
                'SAMEPERIODLASTYEAR moves the dates back one year so you can compare.',
            ],
            'example': {
                'lang': 'dax',
                'code': _code('''
                    Visit Count = COUNTROWS ( Visits )

                    Positive Results =
                    CALCULATE ( [Visit Count], Visits[sputum_result] = "Positive" )

                    Positivity % = DIVIDE ( [Positive Results], [Visit Count] )

                    Visits YTD = TOTALYTD ( [Visit Count], Dates[Date] )

                    Visits Last Year =
                    CALCULATE ( [Visit Count], SAMEPERIODLASTYEAR ( Dates[Date] ) )

                    Revenue = SUMX ( Sales, Sales[Quantity] * Sales[Unit Price] )
                '''),
                'note': ('A count, a filtered count with CALCULATE, a safe ratio with DIVIDE, year to date, '
                         'last year, and a row by row SUMX.'),
            },
            'quiz': [
                {'q': ('The Sales table has Quantity and Unit Price but no revenue column. '
                       'Which measure gives the right revenue?'),
                 'options': ['SUM ( Sales[Quantity] ) * SUM ( Sales[Unit Price] )',
                             'SUMX ( Sales, Sales[Quantity] * Sales[Unit Price] )',
                             'CALCULATE ( SUM ( Sales[Quantity] ) )'],
                 'answer': 1,
                 'why': ('SUMX multiplies on each row, then adds. '
                         'Multiplying two totals gives a much bigger, wrong number.')},
                {'q': 'A matrix shows [Visit Count] by site. Why is the number different on each row?',
                 'options': ['The measure is stored once per row',
                             'DAX recalculates only at refresh',
                             'Each row has its own filter context'],
                 'answer': 2,
                 'why': ('Each row filters the model to its site first, then the measure runs. '
                         'That is filter context.')},
                {'q': 'When is a calculated column the right choice instead of a measure?',
                 'options': ['When you need a value per row to group or slice by, like an age band',
                             'When you need a total that changes with slicers',
                             'When you want the report to refresh faster',
                             'When you need year to date'],
                 'answer': 0,
                 'why': ('A column is stored per row, so it can go on an axis or a slicer. '
                         'Totals that react to filters belong in measures.')},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Interview: security, speed and a REDCap dashboard',
            'goal': ('Explain row level security, performance and incremental refresh, '
                     'and walk through a dashboard built from a REDCap export.'),
            'points': [
                'Row level security (RLS) limits which rows each reader sees. In Desktop you make a role '
                'with a DAX filter on a table; in the Service you add people or groups to that role.',
                'RLS only limits readers: Viewers in the workspace and people who open a shared app. '
                'Workspace Admins, Members and Contributors see all the data.',
                'For speed: load only the columns and rows you need, keep a star schema, use measures, '
                'avoid two way filters, and find slow visuals with Performance Analyzer.',
                'Incremental refresh splits a big table by date and reloads only the recent part, like '
                'the last 10 days. It needs RangeStart and RangeEnd parameters and works best when the filter folds.',
                'From a REDCap export: clean in Power Query (codes to labels, types, unpivot repeated '
                'events), build a star (Patients, Visits, Dates), write measures, publish, set refresh and RLS.',
            ],
            'example': {
                'lang': 'dax',
                'code': _code('''
                    // Modeling > Manage roles > new role "Site staff"
                    // Table: Sites. Filter expression:
                    Sites[manager_email] = USERPRINCIPALNAME ()

                    // Role "North West": a fixed filter on the same table
                    Sites[region] = "North West"

                    // A measure on a card, to test with Modeling > View as
                    Signed In As = USERPRINCIPALNAME ()
                '''),
                'note': ('A dynamic role that matches the signed in email to a site, a fixed role for one '
                         'region, and a measure that shows who you are testing as.'),
            },
            'quiz': [
                {'q': ('A 30 million row visits table takes an hour to refresh, and old rows never change. '
                       'What helps most?'),
                 'options': ['More visuals on fewer pages',
                             'Two way filters on every relationship',
                             'A calculated column for every measure',
                             'Incremental refresh on the visit date'],
                 'answer': 3,
                 'why': ('Incremental refresh reloads only the recent dates and keeps the old ones. '
                         'Each refresh moves far less data.')},
                {'q': ('You set RLS by site. A colleague with the Member role in the workspace '
                       'still sees every site. Why?'),
                 'options': ['RLS does not work with DAX filters',
                             'RLS limits only Viewers and app readers, not Members',
                             'The gateway removes RLS',
                             'RLS works only in Desktop'],
                 'answer': 1,
                 'why': ('People who can edit in the workspace see all data. '
                         'Give readers the Viewer role or share an app with them.')},
                {'q': 'A report page with 25 visuals is slow. What is your first step?',
                 'options': ['Turn every measure into a calculated column',
                             'Remove the date table',
                             'Run Performance Analyzer to find the slow visual and its query'],
                 'answer': 2,
                 'why': ('Measure first, then fix. Performance Analyzer shows the time each visual '
                         'spends on its DAX query and on drawing.')},
            ],
        },
    ],
}
