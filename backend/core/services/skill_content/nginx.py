"""Nginx: web server and reverse proxy, from a first server block to 502 and 504."""

TRACK = {
    'key': 'nginx',
    'name': 'Nginx',
    'blurb': 'Nginx sits in front of a large part of the web and shows up in many job adverts, so you must be able to configure it and explain it even though your server runs Caddy.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'What a web server and reverse proxy do',
            'goal': 'Explain where Nginx sits between the user and your app, and why it is there.',
            'points': [
                'A web server answers HTTP requests. Nginx serves static files (HTML, CSS, JS, images) straight from disk, fast and with little memory.',
                'A reverse proxy takes the request from the internet, passes it to an app server behind it, like gunicorn on 127.0.0.1:8000, and sends the answer back. The user only ever talks to Nginx.',
                'Why bother: one place for HTTPS, many apps behind one IP by domain name, slow clients buffered so the few gunicorn workers stay free, and static files that never touch Python.',
                'Nginx runs a few worker processes, and each handles thousands of connections with an event loop instead of one thread per connection. That is why it stays light under load.',
                'On Ubuntu the config is /etc/nginx/nginx.conf, with sites in sites-available linked into sites-enabled. Many other setups and Docker images use /etc/nginx/conf.d/*.conf instead.',
            ],
            'example': {
                'lang': 'nginx',
                'code': r'''server {
    listen 80;
    server_name example.com;

    location /static/ {
        alias /srv/app/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
    }
}''',
                'note': 'Static files come straight from disk; every other request goes to gunicorn on port 8000.',
            },
            'quiz': [
                {'q': 'Why put Nginx in front of gunicorn instead of opening gunicorn on port 80?',
                 'options': ['gunicorn cannot speak HTTP',
                             'Nginx makes Python code run faster',
                             'Nginx handles slow clients, TLS and static files, so the few gunicorn workers only run Python',
                             'Port 80 is reserved for Nginx'],
                 'answer': 2,
                 'why': 'gunicorn has a small number of workers. A buffering proxy in front keeps them from waiting on slow networks.'},
                {'q': 'A user opens example.com, which runs Nginx in front of Django. Which program does the browser connect to?',
                 'options': ['Nginx, which forwards the request to the app', 'gunicorn directly', 'The database'],
                 'answer': 0,
                 'why': 'The proxy is the only public door. The app server listens on a private address behind it.'},
                {'q': 'Why can one Nginx with a few workers hold thousands of open connections?',
                 'options': ['It starts a new process for every request',
                             'Each worker uses an event loop and serves many connections at once',
                             'It caches every page forever',
                             'It drops users who are idle'],
                 'answer': 1,
                 'why': 'An event loop handles whichever connection is ready. No thread sits blocked waiting on a slow client.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Server blocks, locations and a React app',
            'goal': 'Write a server block that serves a single page React app correctly.',
            'points': [
                'A server block is one site. listen sets the port and server_name the domain names it answers for. If no name matches, Nginx uses the default server for that port.',
                'root sets the folder files come from: with root /var/www/app, a request for /logo.png reads /var/www/app/logo.png. alias replaces the location part of the path instead of adding to it.',
                'location blocks match the path. location = /x matches only that exact path. Otherwise Nginx takes the longest matching prefix, but a matching regex location (~) wins over it unless that prefix is marked ^~.',
                'A React app has one index.html and does its routing in the browser. try_files $uri $uri/ /index.html; serves a real file when there is one and index.html for anything else, so a refresh on /students works.',
                'Send /api/ to the backend in its own location. The React app and the API then share one domain, so the browser needs no CORS setup.',
            ],
            'example': {
                'lang': 'nginx',
                'code': r'''server {
    listen 80;
    server_name app.example.com;
    root /var/www/app/build;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}''',
                'note': 'The built React files come from disk, /api/ goes to Django, and every other path falls back to index.html.',
            },
            'quiz': [
                {'q': 'Users get a 404 when they refresh app.example.com/students on a React app. What fixes it?',
                 'options': ['try_files $uri $uri/ /index.html; in location /', 'A bigger server', 'gzip on;', 'listen 443;'],
                 'answer': 0,
                 'why': 'No file called students exists on disk. The fallback hands index.html to the browser, and React shows the page.'},
                {'q': 'With root /var/www/site; which file does a request for /img/a.png read?',
                 'options': ['/var/www/img/a.png', '/var/www/site/img/a.png', '/img/a.png', '/var/www/site/a.png'],
                 'answer': 1,
                 'why': 'root adds the whole request path to the folder. alias would replace the matched location part instead.'},
                {'q': 'Two sites share one Nginx on port 80. How does Nginx choose the server block for a request?',
                 'options': ['By the client IP', 'It picks one at random', 'By the Host header, matched against server_name', 'By the file size'],
                 'answer': 2,
                 'why': 'The browser sends the domain in the Host header. Nginx matches it to server_name and falls back to the default server.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'proxy_pass and the headers that matter',
            'goal': 'Pass requests to an app server so it still knows the real domain, client IP and scheme.',
            'points': [
                'proxy_pass http://127.0.0.1:8000; sends the request on. Without extra headers the app sees Nginx as the client, plain http as the scheme, and the host from proxy_pass as the domain.',
                "proxy_set_header Host $host keeps the real domain, so Django's ALLOWED_HOSTS and links work. X-Forwarded-For $proxy_add_x_forwarded_for adds the client IP to the chain.",
                "X-Forwarded-Proto $scheme tells the app the user came over https. Django also needs SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https'), or it builds http links and can loop on redirects.",
                'Watch the trailing slash. proxy_pass http://app:8000; passes the path as it is. proxy_pass http://app:8000/; replaces the matched location prefix with /.',
                'client_max_body_size is 1 MB by default; raise it when users upload files, or they get 413. WebSockets also need proxy_http_version 1.1 and the Upgrade and Connection headers.',
            ],
            'example': {
                'lang': 'nginx',
                'code': r'''location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    client_max_body_size 20m;
}''',
                'note': 'The standard header set: the app sees the real domain, the user IP and whether the user came over https.',
            },
            'quiz': [
                {'q': 'Django behind Nginx builds http:// links even though the site is on https. What is missing?',
                 'options': ['gzip on;',
                             'X-Forwarded-Proto from Nginx plus SECURE_PROXY_SSL_HEADER in Django',
                             'A bigger client_max_body_size',
                             'A second server block'],
                 'answer': 1,
                 'why': 'Nginx talks to Django over plain http. Only the header tells Django that the user used https.'},
                {'q': 'Users upload a 5 MB photo and get 413 Request Entity Too Large. Where do you look?',
                 'options': ['X-Forwarded-For', 'The database disk', 'client_max_body_size in Nginx, which is 1 MB by default'],
                 'answer': 2,
                 'why': 'Nginx rejects the body before Django sees it. Raise the limit in the server or location block.'},
                {'q': 'location /api/ { proxy_pass http://app:8000/; } receives /api/users. Which path does the app see?',
                 'options': ['/api/users', '/users', '/api/api/users', '/'],
                 'answer': 1,
                 'why': 'A proxy_pass with a path replaces the matched /api/ part with /. Without the trailing slash the app would see /api/users.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'HTTPS, redirects and gzip',
            'goal': 'Put a site on HTTPS with certbot, send http to https and compress text.',
            'points': [
                "sudo certbot --nginx -d example.com gets a free Let's Encrypt certificate and edits the server block to use it. DNS must point at the server and port 80 must be open for the check.",
                "Let's Encrypt certificates are short lived, so renewal must be automatic. The certbot package installs a renewal timer; certbot renew --dry-run proves renewal will work.",
                'Send all http to https with a small server block on port 80: return 301 https://$host$request_uri;. 301 means moved for good, 302 means moved for now.',
                'gzip on; with gzip_types for CSS, JS, JSON and SVG cuts transfer size a lot. text/html is always compressed. Skip images and zip files; they are already compressed.',
                'For HTTP/2 on Nginx 1.25.1 and later, write http2 on; inside the server block. The older listen 443 ssl http2; form still works but is deprecated.',
            ],
            'example': {
                'lang': 'nginx',
                'code': r'''server {
    listen 80;
    server_name example.com;
    return 301 https://$host$request_uri;
}
server {
    listen 443 ssl;
    http2 on;
    server_name example.com;
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;
    location / {
        proxy_pass http://127.0.0.1:8000;
    }
}''',
                'note': 'Port 80 only redirects; port 443 holds the certificate certbot made, HTTP/2 and gzip.',
            },
            'quiz': [
                {'q': 'certbot cannot get a certificate for shop.example.com. What do you check first?',
                 'options': ['That DNS for shop.example.com points at this server and port 80 is open',
                             'That gzip is on',
                             'That the app has a database',
                             'That http2 is on'],
                 'answer': 0,
                 'why': "Let's Encrypt must reach your server by that name to check you control it. Wrong DNS or a closed port fails the check."},
                {'q': 'Which line sends every http request to the same page on https?',
                 'options': ['rewrite ^ http://$host;',
                             'return 301 https://$host$request_uri;',
                             'proxy_pass https://$host;',
                             'try_files https://$host;'],
                 'answer': 1,
                 'why': '$host keeps the domain and $request_uri keeps the path and query, so users land on the same page.'},
                {'q': 'Why not add image/jpeg to gzip_types?',
                 'options': ['Nginx cannot read images',
                             'Browsers refuse gzipped images',
                             'JPEG is already compressed, so gzip spends CPU and saves almost nothing'],
                 'answer': 2,
                 'why': 'Compressing compressed data gains little. Spend the CPU on text, where gzip often saves most of the size.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Load balancing, timeouts, 502 and 504',
            'goal': 'Explain load balancing, safe reloads and the usual causes of 502 and 504.',
            'points': [
                'An upstream block lists app servers. Requests go round robin by default; least_conn picks the least busy. max_fails and fail_timeout rest a failing server. Active health checks are an Nginx Plus feature.',
                'Run nginx -t, then systemctl reload nginx. A reload starts new workers on the new config and lets old ones finish, so no request is cut. A restart with a broken config leaves the site down.',
                "502 Bad Gateway: Nginx got no valid answer from the app. It is down, on another port, or crashed mid request. 'Connection refused' in /var/log/nginx/error.log means nothing listens there.",
                "504 Gateway Timeout: the app is alive but slower than proxy_read_timeout (60s by default). Find the slow query or job first. If gunicorn's own timeout (30s) is shorter, it kills the worker and users get a 502.",
                'Cache static files hard: expires 1y on hashed names like main.3f9a1c.js. Never cache index.html for long, or users keep the old app after a deploy.',
            ],
            'example': {
                'lang': 'nginx',
                'code': r'''upstream app {
    least_conn;
    server 127.0.0.1:8001 max_fails=3 fail_timeout=30s;
    server 127.0.0.1:8002 max_fails=3 fail_timeout=30s;
}
server {
    listen 80;
    server_name example.com;
    location /static/ {
        alias /srv/app/static/;
        expires 1y;
    }
    location / {
        proxy_pass http://app;
        proxy_read_timeout 60s;
    }
}''',
                'note': 'Two gunicorn copies share the load and static files are cached for a year; test with nginx -t, then reload.',
            },
            'quiz': [
                {'q': 'Users see 502 Bad Gateway right after a deploy. What is the most likely cause?',
                 'options': ['A slow database query',
                             'The app container is not up yet or listens on a different port',
                             'The certificate expired',
                             'gzip is off'],
                 'answer': 1,
                 'why': 'Nginx could not connect to the app at all. A slow query would give a 504 instead.'},
                {'q': 'A report page fails with 504 after exactly 60 seconds. What does that point to?',
                 'options': ['The app is down',
                             'DNS is wrong',
                             'The disk is full',
                             'The request runs longer than proxy_read_timeout, so find the slow work'],
                 'answer': 3,
                 'why': '60 seconds is the default proxy_read_timeout. Fix the slow query or move the work to a background job.'},
                {'q': 'Why run nginx -t before you reload?',
                 'options': ['It checks the config, so a typo is caught before it can take the site down',
                             'It makes the reload faster',
                             'It renews certificates',
                             'It clears the cache'],
                 'answer': 0,
                 'why': 'nginx -t reads every file and names the line with the error. Fix it, then reload.'},
            ],
        },
    ],
}
