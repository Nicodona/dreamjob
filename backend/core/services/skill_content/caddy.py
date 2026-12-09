"""Caddy 2: the Caddyfile, automatic HTTPS, on demand TLS and running it in production."""

TRACK = {
    'key': 'caddy',
    'name': 'Caddy',
    'blurb': 'One Caddy sits in front of every app on your server, so you should explain how it works as well as you run it.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'What Caddy is and why automatic HTTPS matters',
            'goal': 'Say what Caddy does and why its automatic HTTPS is the main reason people pick it.',
            'points': [
                'Caddy is a web server and reverse proxy written in Go and shipped as one binary. Like Nginx it serves files and proxies to apps, but its config is much shorter.',
                'Give a site a domain name and Caddy gets a certificate, renews it before it expires and redirects http to https. No certbot, no cron job.',
                'This matters because certificates expire. A forgotten manual renewal takes a real site down with browser warnings; Caddy makes renewal part of the server itself.',
                'Config is a Caddyfile for people or JSON for the admin API, and the Caddyfile is turned into JSON when it loads. HTTP/2 and HTTP/3 are on by default.',
                'In Docker, keep /data in a named volume. It holds the certificates and the ACME account; lose it and Caddy must get every certificate again, which can hit rate limits.',
            ],
            'example': {
                'lang': 'caddy',
                'code': r'''example.com {
    reverse_proxy 127.0.0.1:8000
}

www.example.com {
    redir https://example.com{uri} permanent
}''',
                'note': 'A few lines give a proxied site with a real certificate, renewal, an http to https redirect and www sent to the main name.',
            },
            'quiz': [
                {'q': 'What must you add to a Caddyfile to get HTTPS for example.com?',
                 'options': ['A tls block with certificate file paths',
                             'Nothing beyond the site address example.com; Caddy gets and renews the certificate',
                             'A certbot cron job',
                             'listen 443 ssl;'],
                 'answer': 1,
                 'why': 'A site address with a real domain turns on automatic HTTPS. The tls directive is only for changing the defaults.'},
                {'q': 'Caddy runs in Docker with no volume on /data. What happens when you recreate the container?',
                 'options': ['Nothing changes',
                             'It serves plain http from then on',
                             'It must get every certificate again, which can hit rate limits'],
                 'answer': 2,
                 'why': 'Certificates and the ACME account live in /data. Without a volume they are lost with the old container.'},
                {'q': 'Why is automatic renewal more than a convenience?',
                 'options': ['Certificates expire, and a missed manual renewal breaks the site with browser warnings',
                             'Renewal is only free in Caddy',
                             'Browsers ask for a new certificate every day'],
                 'answer': 0,
                 'why': 'Expiry is certain and people forget. Making renewal automatic removes a common cause of outages.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'The Caddyfile: sites, proxies and files',
            'goal': 'Read and write a Caddyfile with site blocks, reverse_proxy, file_server and handle.',
            'points': [
                'A site block starts with one or more addresses and holds directives in braces. A block at the very top with no address holds global options, like the email for your certificate account.',
                'reverse_proxy app:8000 sends requests to an app. Unlike Nginx, it passes the Host header and sets X-Forwarded-For and X-Forwarded-Proto for you.',
                'root * /srv/app plus file_server serves files. For a React app add try_files {path} /index.html so unknown paths get index.html. encode zstd gzip compresses; header sets or removes headers.',
                'handle blocks are exclusive: only one runs, the most specific match, and a handle with no matcher catches the rest. handle_path works the same but strips the matched prefix first.',
                'Caddy runs directives in its own fixed order, not the order you type them. handle blocks make the flow clear: one for /api/*, one with no matcher for everything else.',
            ],
            'example': {
                'lang': 'caddy',
                'code': r'''{
    email admin@example.com
}

app.example.com {
    encode zstd gzip
    header -Server
    handle /api/* {
        reverse_proxy app:8000
    }
    handle {
        root * /srv/app
        try_files {path} /index.html
        file_server
    }
}''',
                'note': 'API calls go to the Django container; everything else is the built React app, with a fallback to index.html.',
            },
            'quiz': [
                {'q': 'You write handle_path /api/* { reverse_proxy app:8000 } and call /api/users. Which path does the app see?',
                 'options': ['/users', '/api/users', '/api/api/users', '/'],
                 'answer': 0,
                 'why': 'handle_path strips the matched /api prefix before the request goes on. Plain handle would keep /api/users.'},
                {'q': 'Where does the email for your certificate account go?',
                 'options': ['Inside every site block',
                             'In the global options block at the top, with no address',
                             'In a file called email.txt',
                             'Caddy has no such option'],
                 'answer': 1,
                 'why': 'Settings for the whole server, like email and on_demand_tls, live in the global options block.'},
                {'q': 'A React route like /students/42 gives 404 on refresh. Which line fixes it?',
                 'options': ['encode gzip', 'header -Server', 'reverse_proxy /index.html', 'try_files {path} /index.html'],
                 'answer': 3,
                 'why': 'No file called /students/42 exists. try_files falls back to index.html and React draws the page.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'How automatic HTTPS works',
            'goal': 'Explain the ACME steps behind a certificate and what must be true for them to pass.',
            'points': [
                "Caddy talks to a certificate authority with the ACME protocol. By default it asks Let's Encrypt, and if that fails it tries ZeroSSL. Both are free.",
                'The CA must see that you control the name. The HTTP challenge fetches a token on port 80; the TLS-ALPN challenge uses port 443. So DNS must point at the server and those ports must be open.',
                'The DNS challenge puts a TXT record in your DNS zone instead. It is the only way to get a wildcard certificate like *.example.com, and Caddy needs a plugin for your DNS provider.',
                'Caddy renews in the background well before expiry and retries if the CA is down. Certificates and the account sit in its data folder, which must survive restarts.',
                "When issuance fails, Caddy's log says why: DNS not pointing here yet, port 80 or 443 blocked, or rate limits after many failed tries. Try new setups against the Let's Encrypt staging CA first.",
            ],
            'example': {
                'lang': 'bash',
                'code': r'''# 1. Does DNS point at this server?
dig +short shop.example.com
# 2. Does port 80 reach Caddy? Expect a redirect to https.
curl -I http://shop.example.com
# 3. What did Caddy say about this name?
docker logs caddy 2>&1 | grep -i 'shop.example.com' | tail -20
# 4. Which certificate is served, and until when?
echo | openssl s_client -connect shop.example.com:443 -servername shop.example.com 2>/dev/null | openssl x509 -noout -issuer -dates''',
                'note': 'Check DNS, then the port, then Caddy\'s own log, then the certificate it actually serves.',
            },
            'quiz': [
                {'q': 'A new subdomain gets no certificate, and dig shows the IP of another server. What is wrong?',
                 'options': ['ZeroSSL is down',
                             'Caddy needs a restart',
                             'DNS still points elsewhere, so the CA cannot reach this server for the challenge',
                             'gzip is off'],
                 'answer': 2,
                 'why': 'The CA follows DNS. Until the name points here, every HTTP or TLS-ALPN challenge lands on the wrong machine.'},
                {'q': 'Which challenge do you need for a wildcard certificate like *.example.com?',
                 'options': ['HTTP-01', 'DNS-01', 'TLS-ALPN-01'],
                 'answer': 1,
                 'why': 'Wildcards can only be proved through DNS, because no single server answers for every name.'},
                {'q': 'Why keep port 80 open on a site that is https only?',
                 'options': ['Caddy uses it for the HTTP challenge and to redirect users who type http',
                             'Browsers need it for HTTP/3',
                             'Docker needs it to start',
                             'There is no reason'],
                 'answer': 0,
                 'why': 'The TLS-ALPN challenge on 443 can work alone, but port 80 gives the HTTP challenge and the redirect.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'On demand TLS for many customer subdomains',
            'goal': 'Serve certificates for subdomains you do not know in advance, without letting anyone abuse it.',
            'points': [
                'Normal automatic HTTPS needs every domain in the Caddyfile. On demand TLS gets the certificate during the first TLS handshake for a name instead, so a new customer subdomain needs no config edit.',
                "Without a check, anyone could point random names at your IP and make Caddy request certificates until you hit the CA's rate limits. Caddy's docs call the check required in production.",
                'Before each new certificate, Caddy calls your ask URL with ?domain=the.name. A 2xx answer means yes; any other status cancels it and that handshake fails.',
                'Turn it on per site with tls { on_demand } and set ask in the global on_demand_tls block. The first visitor to a new name waits a moment; after that the certificate comes from storage.',
                'The ask endpoint should answer in milliseconds and need not be public. It suits a platform where each school gets its own subdomain: the app decides which names are real, Caddy does the certificates.',
            ],
            'example': {
                'lang': 'caddy',
                'code': r'''{
    on_demand_tls {
        ask http://app:8000/internal/tls-check
    }
}

https:// {
    tls {
        on_demand
    }
    reverse_proxy app:8000
}''',
                'note': 'Any name that reaches port 443 gets a certificate only if the app answers 2xx for it.',
            },
            'quiz': [
                {'q': 'Why is the ask endpoint essential with on demand TLS?',
                 'options': ['It makes handshakes faster',
                             'It is where Caddy stores the keys',
                             'It turns on HTTP/3',
                             'It stops random names pointed at your IP from making Caddy request certificates'],
                 'answer': 3,
                 'why': 'Without it, a stranger can burn your rate limits and fill your storage. The app says which names are real.'},
                {'q': 'Caddy calls the ask URL for newschool.example.com and gets a 404. What happens?',
                 'options': ['Caddy gets the certificate anyway',
                             'No certificate is issued and that TLS handshake fails',
                             'Caddy uses a wildcard certificate',
                             'Caddy asks ZeroSSL instead'],
                 'answer': 1,
                 'why': 'Only a 2xx answer allows issuance. Anything else cancels it, which keeps unknown names out.'},
                {'q': 'With on demand TLS, when does Caddy get a certificate for a name?',
                 'options': ['At the first TLS handshake for that name, after the ask check passes',
                             'Only when Caddy starts',
                             'When you run caddy reload',
                             'Once a month on a timer'],
                 'answer': 0,
                 'why': 'That is what on demand means. Later visits use the stored certificate, and Caddy renews it like any other.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Caddy in production, and Caddy vs Nginx',
            'goal': 'Change Caddy safely, proxy to containers, balance two replicas and compare it honestly with Nginx.',
            'points': [
                'caddy validate checks a config. caddy reload applies it through the admin API with no downtime, and if the new config fails to load, the old one keeps running. A restart drops open connections.',
                'A single file bind mount follows the file inode. Tools that save by writing a new file, like sed -i, leave the container on the old copy. Append or edit in place, or mount the folder.',
                'In Docker, put Caddy and the apps on one network and proxy by container name: reverse_proxy shop-app:8000. Only Caddy publishes ports 80 and 443; app ports stay private.',
                'For two replicas, list both upstreams. health_uri turns on active checks, so a failing replica gets no traffic until it passes again, and lb_try_duration retries the other one meanwhile.',
                'Caddy vs Nginx, honestly: Caddy wins on automatic HTTPS, on demand TLS and short config. Nginx has more years of guides and modules and is the default in many companies. Both are fast enough for most apps.',
            ],
            'example': {
                'lang': 'text',
                'code': r'''# Caddyfile
app.example.com {
    reverse_proxy app-1:8000 app-2:8000 {
        lb_policy round_robin
        lb_try_duration 5s
        health_uri /healthz
        health_interval 10s
        health_timeout 3s
    }
}

# after each edit
docker exec caddy caddy validate --config /etc/caddy/Caddyfile
docker exec caddy caddy reload --config /etc/caddy/Caddyfile''',
                'note': 'Two replicas with active health checks and retries; validate first, then reload with no downtime.',
            },
            'quiz': [
                {'q': 'You edited the Caddyfile. What is the safe order?',
                 'options': ['caddy reload, then caddy validate',
                             'caddy validate, then caddy reload',
                             'docker restart caddy, then caddy validate',
                             'Wait, Caddy reads the file every minute'],
                 'answer': 1,
                 'why': 'validate catches mistakes first. reload then swaps the config with no dropped connections.'},
                {'q': 'One of two app replicas crashes. What makes Caddy stop sending users to it?',
                 'options': ['encode gzip',
                             'Nothing, users get errors until you edit the Caddyfile',
                             'Health checks with health_uri, and lb_try_duration to retry the other replica'],
                 'answer': 2,
                 'why': 'Active checks mark the replica down, and retries hide the failure from the user while that happens.'},
                {'q': 'An interviewer asks when you would still pick Nginx over Caddy. Which answer is fair?',
                 'options': ['When the team already runs Nginx or needs a module only Nginx has',
                             'Never, Caddy is better in every way',
                             'Whenever the site needs HTTPS',
                             'Whenever the apps run in Docker'],
                 'answer': 0,
                 'why': 'Both are good proxies. Team habits and the modules you need are real reasons; HTTPS and Docker are not.'},
            ],
        },
    ],
}
