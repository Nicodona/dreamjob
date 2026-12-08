"""The owner's profile, taken from his two resumes (the 2026 CV and the one
written for Alignerr). `manage.py setup_owner` loads it once; after that the
profile is edited in the app, and this file is only the starting point."""

PROFILE = {
    'full_name': 'Njei Nicodemus Mbacham',
    'headline': 'Software Engineer | Python, SQL, JavaScript | Data Engineering',
    'email': 'njeinicodona@gmail.com',
    'phone': '+237 680 949 841',
    'location': 'Bamenda, Cameroon',
    'timezone_label': 'UTC+1',
    'links': {
        'github': 'https://github.com/nicodona',
        'linkedin': 'https://www.linkedin.com/in/njei-nicodemus-mbacham-281a7b1b3',
        'portfolio': 'https://nico.martac.org',
    },
    'summary': (
        "Computer engineer with a Master's degree in Computer Engineering and three years of professional "
        'experience writing production Python, SQL and JavaScript: Django and React applications, ETL '
        'pipelines in pandas and polars, and automated reporting for clinical research. I build and ship '
        'complete web and mobile applications, run the Linux servers they live on, and teach Advanced Level '
        'computer science, which means judging code and written answers against a marking scheme and '
        'explaining clearly why a solution is right or where it fails.'
    ),
    'skills': {
        'Languages': ['Python', 'SQL', 'JavaScript', 'C', 'C++', 'Bash', 'PowerShell', 'MATLAB'],
        'Frameworks': ['Django', 'Django REST Framework', 'React', 'React Native', 'Node.js', 'Flutter', 'REST APIs'],
        'Data': ['PostgreSQL', 'MySQL', 'pandas', 'polars', 'ETL', 'Apache Airflow', 'Power BI', 'DAX',
                 'Power Query', 'REDCap', 'Jupyter', 'Excel', 'data validation'],
        'Tools': ['Git', 'GitHub', 'Docker', 'Linux', 'Ubuntu', 'AWS', 'n8n', 'Power Automate', 'SharePoint',
                  'Windows Server', 'networking'],
        'Working with people': ['Teaching', 'Technical writing', 'Code review against a marking scheme',
                                'Leading small teams', 'Training interns'],
    },
    'experience': [
        {
            'title': 'Data Management Officer',
            'company': 'CHPR, Tuberculosis Reference Laboratory',
            'place': 'Bamenda, Cameroon',
            'start': 'Dec 2025', 'end': 'Present',
            'bullets': [
                'Build and maintain Python ETL pipelines (pandas, polars) that clean, validate and load clinical study exports from REDCap into SharePoint, keeping every run traceable and reproducible.',
                'Design REDCap projects end to end for active tuberculosis research studies: instruments, branching logic, data dictionaries, user roles and data quality rules.',
                'Schedule and monitor REDCap exports, SharePoint synchronisation, alerts and Power BI refreshes with Apache Airflow, Power Automate and n8n.',
                'Build Power BI dashboards with DAX and Power Query that report enrollment, screening, diagnostics and study performance to principal investigators.',
                'Administer the on-premise REDCap server: installation, hardening, backups, performance tuning and uptime monitoring.',
                'Supported data management and statistical reporting for pooled testing research that contributed to WHO accreditation, and co-led the data and IT set-up of a near point-of-care TB testing study in Ngaoundere.',
            ],
        },
        {
            'title': 'Software Engineer',
            'company': 'CCEC Bamenda',
            'place': 'Bamenda, Cameroon',
            'start': 'Oct 2023', 'end': 'Dec 2025',
            'bullets': [
                'Designed, built and deployed a School Management System with a Django (Python) back end, React (JavaScript) front end and PostgreSQL database, covering student, staff, academic, finance and communication modules.',
                'Implemented authentication and role-based authorization, including a custom user model for the different staff and student roles.',
                'Automated report cards, mark sheets and performance statistics, generating PDF results and charts with Python data analysis libraries.',
                'Deployed the system on a secured school network running Ubuntu, scripted the deployment, and set up AWS-based backups for data continuity.',
            ],
        },
        {
            'title': 'Founder and CEO',
            'company': 'Dot404 Engineering',
            'place': 'Bamenda, Cameroon',
            'start': 'May 2025', 'end': 'Present',
            'bullets': [
                'Lead small teams building MVP software projects, tracking delivery through regular evaluation.',
                'Train interns in practical software development.',
            ],
        },
        {
            'title': 'Computer Science Teacher and IT Assistant (part-time)',
            'company': 'CCC Mankon',
            'place': 'Bamenda, Cameroon',
            'start': 'Sep 2023', 'end': 'Present',
            'bullets': [
                'Teach Advanced Level computer science: programming, SQL, operating systems and computer architecture.',
                'Assess student code and written work, mark national GCE examinations, supervise GCE practicals, and serve as a regional mock examiner for Advanced Level ICT and Computer Science.',
                "Run hands-on lab sessions in software and web development and maintain the school's lab systems.",
            ],
        },
        {
            'title': 'IT Administrator',
            'company': 'Caroma',
            'place': 'Bamenda, Cameroon',
            'start': 'Jan 2021', 'end': 'Oct 2025',
            'bullets': [
                'Installed and maintained Windows and Ubuntu systems, LAN and WAN networks, backups, patches and antivirus tooling, using scripts to automate routine maintenance.',
                'Resolved hardware, software and network issues for staff, on site and remotely.',
            ],
        },
    ],
    'education': [
        {'title': "Master's Degree in Computer Engineering", 'school': 'University of Bamenda', 'years': 'Oct 2023 - Jul 2024'},
        {'title': "Bachelor's Degree in Computer Engineering", 'school': 'University of Bamenda (NAHPI)', 'years': 'Oct 2019 - Jul 2023'},
    ],
    'certifications': [
        'Software Engineering, ALX Africa (2023)',
        'Python Programming Essentials, Cisco Networking Academy (2023)',
        'Introduction to Cybersecurity, Cisco Networking Academy (2023)',
    ],
    'languages': [
        'English: fluent, language of education and work (IELTS General 6.5)',
        'Cameroonian Pidgin English: fluent',
        'French: basic',
    ],
    'awards': [
        'Overall Best Graduate, National Higher Polytechnic Institute, University of Bamenda (2023)',
        'Student Union Project Coordinator, NAHPI Student Association (2022/2023)',
        'Project Coordinator (volunteer), Godwithus Charity Foundation, USA/Cameroon (2020 to now)',
    ],
    'target_roles': [
        'Software Engineer', 'Full Stack Developer', 'Backend Engineer', 'Python Developer', 'Django Developer',
        'Data Engineer', 'Analytics Engineer', 'Data Analyst', 'BI Developer', 'React Developer',
        'Clinical Data Manager', 'REDCap Developer', 'Automation Engineer', 'AI Trainer', 'Code Reviewer',
    ],
    'min_salary_usd': 30000,
}

# Words the weekly search looks for, with how much each one counts. Built from
# the resume: the more a skill was used at work, the more it weighs.
SKILL_WEIGHTS = {
    'python': 10, 'django': 10, 'sql': 8, 'postgresql': 8, 'postgres': 8, 'react': 8, 'javascript': 7,
    'etl': 8, 'pandas': 7, 'polars': 6, 'data pipeline': 7, 'data pipelines': 7, 'data engineering': 7,
    'rest api': 6, 'rest apis': 6, 'api': 3, 'power bi': 7, 'dax': 5, 'power query': 5, 'redcap': 10,
    'airflow': 6, 'n8n': 6, 'automation': 5, 'power automate': 5, 'sharepoint': 4, 'excel': 3,
    'react native': 7, 'node.js': 5, 'nodejs': 5, 'node': 3, 'flutter': 4, 'docker': 5, 'linux': 5,
    'ubuntu': 3, 'aws': 4, 'git': 2, 'github': 2, 'mysql': 4, 'bash': 3, 'jupyter': 3, 'dashboard': 4,
    'dashboards': 4, 'reporting': 3, 'data quality': 5, 'data validation': 5, 'clinical data': 9,
    'clinical research': 7, 'public health': 6, 'health data': 6, 'full stack': 8, 'full-stack': 8,
    'fullstack': 8, 'backend': 6, 'back-end': 6, 'back end': 6, 'web application': 4, 'mobile app': 4,
    'teaching': 3, 'mentoring': 3, 'technical writing': 4, 'code review': 5, 'expo': 4, 'drf': 5,
    'typescript': 2, 'html': 2, 'css': 2, 'celery': 2, 'data analysis': 5, 'data analyst': 5,
    'business intelligence': 5, 'tableau': 2, 'networking': 2, 'system administration': 4, 'sysadmin': 4,
}

# Asked for in adverts but not on the resume. Seeing these is not a reason to
# skip a job; they are counted to show which skills to learn next.
GAP_WORDS = [
    'typescript', 'kubernetes', 'terraform', 'go', 'golang', 'rust', 'java', 'kotlin', 'swift', 'c#', '.net',
    'ruby', 'rails', 'php', 'laravel', 'vue', 'angular', 'next.js', 'graphql', 'spark', 'databricks',
    'snowflake', 'dbt', 'kafka', 'bigquery', 'redshift', 'azure', 'gcp', 'fastapi', 'flask', 'pytorch',
    'tensorflow', 'machine learning', 'llm', 'langchain', 'elasticsearch', 'redis', 'mongodb', 'ci/cd',
    'jenkins', 'microservices', 'scala', 'tailwind', 'looker', 'sas', 'r programming', 'salesforce',
]
