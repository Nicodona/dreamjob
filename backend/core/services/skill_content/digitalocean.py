"""DigitalOcean: droplets, networking, backups, managed services, then running many apps on one server."""
from textwrap import dedent


def _code(text):
    return dedent(text).strip('\n')


TRACK = {
    'key': 'digitalocean',
    'name': 'DigitalOcean',
    'blurb': 'You run your own apps on a DigitalOcean droplet, so you should explain how you set it up, protect it, back it up and fix it when it is slow.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Droplets and the first steps on a new server',
            'goal': 'Create a droplet and make a fresh Ubuntu server safe in the first ten minutes.',
            'points': [
                'A droplet is a virtual server. You pick a region (like FRA1 or LON1), an image (like Ubuntu '
                '24.04 LTS) and a size: vCPUs, memory and SSD disk.',
                'Basic droplets share CPU with other customers. General Purpose and CPU-Optimized droplets '
                'get dedicated CPU, for steady heavy load.',
                'Choose SSH key login and add your public key when you create the droplet. A key is far '
                'harder to guess than a password.',
                'First steps: update the packages, make a normal user with sudo, copy your key to it, then '
                'turn off root login and password login over SSH.',
                'Turn on a firewall before you start any app: allow SSH, HTTP and HTTPS only. Keep security '
                'updates automatic with unattended-upgrades.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # as root, the first time
                    apt update && apt upgrade -y
                    adduser deploy
                    usermod -aG sudo deploy
                    rsync --archive --chown=deploy:deploy ~/.ssh /home/deploy

                    # in /etc/ssh/sshd_config set:
                    #   PermitRootLogin no
                    #   PasswordAuthentication no
                    systemctl restart ssh

                    ufw allow OpenSSH
                    ufw allow 80,443/tcp
                    ufw enable
                '''),
                'note': ('Update, add a sudo user with your key, close root and password SSH, then allow only '
                         'SSH and web traffic; test the new login in a second window before you log out.'),
            },
            'quiz': [
                {'q': 'Why work as a normal user with sudo instead of root?',
                 'options': ['Root cannot run Docker',
                             'Ubuntu locks root after a week',
                             'A mistake or a stolen session does less harm, and sudo keeps a log'],
                 'answer': 2,
                 'why': ('sudo makes you ask on purpose for root power. '
                         'Every sudo command is written to the auth log.')},
                {'q': 'Before you set PasswordAuthentication no, what must you check?',
                 'options': ['That SSH key login works for the new user',
                             'That droplet backups are on',
                             'That ufw is turned off'],
                 'answer': 0,
                 'why': ('If the key does not work, you lock yourself out. '
                         'Test it in a second window while the first stays open.')},
                {'q': 'You create a block storage volume. Which droplets can it attach to?',
                 'options': ['Any droplet in any region',
                             'A droplet in the same region',
                             'Only droplets made from the same image'],
                 'answer': 1,
                 'why': ('Volumes, like reserved IPs, belong to one region. '
                         'They attach only to droplets there.')},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Networking: firewalls, reserved IPs, DNS and VPC',
            'goal': 'Explain how traffic reaches your droplet and which layer can block it.',
            'points': [
                'A cloud firewall runs in DigitalOcean\'s network, before traffic reaches the droplet. One '
                'firewall can cover many droplets by tag, and it costs nothing.',
                'ufw runs inside the droplet. Docker writes its own rules, so ports it publishes skip ufw. A '
                'cloud firewall still blocks them, so make it the main gate.',
                'A reserved IP is a fixed public address you can move to another droplet in the same region. '
                'Point DNS at it and you can swap servers without touching DNS.',
                'DNS records: A maps a name to an IPv4 address, AAAA to IPv6, CNAME makes a name an alias of '
                'another name, and TXT holds text for checks like SPF or proof that you own the domain.',
                'A VPC is a private network in one region. Droplets in it talk over private IPs, so a '
                'database can listen there and never on the public address.',
            ],
            'example': {
                'lang': 'text',
                'code': _code('''
                    ; name                  type   value
                    example.org.            A      203.0.113.10
                    example.org.            AAAA   2001:db8::10
                    www.example.org.        CNAME  example.org.
                    apply.example.org.      A      203.0.113.10
                    example.org.            TXT    "v=spf1 include:_spf.google.com ~all"
                    _dmarc.example.org.     TXT    "v=DMARC1; p=none"
                '''),
                'note': ('Two sites on one droplet (the main name and apply), www as an alias of the main '
                         'name, and TXT records that mail servers check.'),
            },
            'quiz': [
                {'q': ('Docker publishes port 5432 on your droplet, and ufw denies 5432. '
                       'Can the internet reach the database?'),
                 'options': ['No, ufw blocks it',
                             'Yes, Docker\'s rules skip ufw; a cloud firewall would block it',
                             'Only over IPv6'],
                 'answer': 1,
                 'why': ('Docker adds its own iptables rules ahead of ufw. '
                         'A cloud firewall sits outside the droplet, so Docker cannot open it.')},
                {'q': 'You want www.example.org to follow example.org wherever it points. Which record?',
                 'options': ['A', 'TXT', 'CNAME', 'MX'],
                 'answer': 2,
                 'why': ('A CNAME makes one name an alias of another. '
                         'Change the main A record and www follows.')},
                {'q': 'Why point DNS at a reserved IP instead of the droplet\'s own IP?',
                 'options': ['You can move the IP to a new droplet and DNS stays the same',
                             'Reserved IPs are faster',
                             'DNS cannot point at a droplet\'s own IP'],
                 'answer': 0,
                 'why': ('DNS changes take time to spread. '
                         'Moving a reserved IP is one click and works at once.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'Backups and snapshots: know the difference',
            'goal': 'Choose between backups and snapshots, restore from one, and prove a backup works.',
            'points': [
                'Backups are automatic images of the whole droplet, taken daily or weekly and kept for a set '
                'time. You turn them on per droplet and pay a share of the droplet price.',
                'Snapshots are images you take when you choose, like before an upgrade. You pay per GB per '
                'month, and they stay until you delete them.',
                'Both copy the disk at one moment, so a busy database can be caught mid write. Also take a '
                'real database dump (pg_dump) and keep a copy off the droplet.',
                'To restore, rebuild the droplet from a backup or snapshot (this replaces its disk), or create '
                'a new droplet from it and check it before you switch.',
                'A backup is only real once you have restored it. Now and then, restore a dump into a test '
                'database and count the rows.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # before an upgrade: a snapshot you can roll back to
                    doctl compute droplet-action snapshot 123456789 --snapshot-name before-upgrade --wait

                    # nightly: dump the database from its container, keep 14 days
                    docker exec app-db pg_dump -U app -Fc app > /opt/backups/app-$(date +%F).dump
                    find /opt/backups -name "*.dump" -mtime +14 -delete

                    # test a restore into a throwaway database
                    docker exec app-db createdb -U app restore_test
                    docker exec -i app-db pg_restore -U app -d restore_test < /opt/backups/app-$(date +%F).dump
                    docker exec app-db psql -U app -d restore_test -c "select count(*) from students;"
                    docker exec app-db dropdb -U app restore_test
                '''),
                'note': 'A snapshot before risky work, a nightly dump with 14 days kept, and a restore test you can run any day.',
            },
            'quiz': [
                {'q': 'You are about to upgrade Ubuntu to a new release. What do you take first?',
                 'options': ['Nothing, the weekly backup is enough',
                             'A snapshot, so you can go back to this exact moment',
                             'A screenshot of the control panel'],
                 'answer': 1,
                 'why': ('The last backup may be days old. '
                         'A snapshot right before the upgrade loses nothing if you roll back.')},
                {'q': 'Why keep pg_dump files when droplet backups are on?',
                 'options': ['A dump is a clean database copy you can restore anywhere',
                             'Droplet backups leave out Docker volumes and their data',
                             'Droplet backups are kept for one day only'],
                 'answer': 0,
                 'why': ('A disk image can catch the database mid write. '
                         'A dump is consistent and does not depend on that one droplet.')},
                {'q': 'When do you know a backup works?',
                 'options': ['When the backup job says success',
                             'When the file size looks right',
                             'When you have restored it and checked the data'],
                 'answer': 2,
                 'why': ('A job can succeed and still write an empty or broken file. '
                         'Only a restore proves it.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'Managed services or run it yourself',
            'goal': 'Decide when to pay for a managed DigitalOcean service and when to run it yourself.',
            'points': [
                'Managed PostgreSQL: DigitalOcean runs the server, the updates and daily backups with point in '
                'time restore, and can add standby nodes for failover. You get a connection string.',
                'Spaces is object storage that speaks the S3 API. The aws cli, boto3 and django-storages work '
                'with it once you set the endpoint, like https://fra1.digitaloceanspaces.com.',
                'App Platform builds and runs your app from a GitHub repo or a container image. It handles '
                'HTTPS, scaling and a deploy on each push. No server to manage, but less control.',
                'Run it yourself when money matters most, the load is small, and you can patch, back up and '
                'watch it. With Postgres in Docker on a droplet, backups and upgrades are your job.',
                'Pay for managed when downtime or lost data would cost more than the bill. A middle path: '
                'apps in Docker on a droplet, a managed database, files in Spaces.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # Spaces keys come from the Spaces access keys page, not from an API token
                    aws configure --profile spaces
                    aws s3 mb s3://my-backups --profile spaces \\
                        --endpoint-url https://fra1.digitaloceanspaces.com
                    aws s3 cp app.dump s3://my-backups/db/ --profile spaces \\
                        --endpoint-url https://fra1.digitaloceanspaces.com
                    aws s3 ls s3://my-backups/db/ --profile spaces \\
                        --endpoint-url https://fra1.digitaloceanspaces.com

                    # connect to a managed PostgreSQL cluster (it requires TLS)
                    psql "postgresql://doadmin:PASSWORD@db-postgresql-fra1-12345-do-user-1-0.b.db.ondigitalocean.com:25060/defaultdb?sslmode=require"
                '''),
                'note': 'The normal AWS CLI talking to Spaces through its endpoint, and a psql login to a managed database.',
            },
            'quiz': [
                {'q': 'Your Django app saves uploads with django-storages on S3. You move to Spaces. What changes?',
                 'options': ['You rewrite the upload code for a new API',
                             'The endpoint URL, the bucket and the keys',
                             'Nothing, your AWS keys work on Spaces'],
                 'answer': 1,
                 'why': ('Spaces speaks the S3 API, so the code stays. '
                         'Only the settings point to a new place with new keys.')},
                {'q': 'A small school app, a tight budget, and you can run the server yourself. What fits best?',
                 'options': ['App Platform, managed PostgreSQL and Spaces',
                             'A Kubernetes cluster',
                             'Docker Compose on one droplet, with dumps copied off it and tested'],
                 'answer': 2,
                 'why': ('One droplet is the cheapest setup that works. '
                         'Tested off site dumps cover the risk you take on.')},
                {'q': 'What does managed PostgreSQL give you that a Postgres container on your droplet does not?',
                 'options': ['Automatic backups with point in time restore, and optional standby failover',
                             'Faster queries in every case',
                             'Free hosting'],
                 'answer': 0,
                 'why': ('DigitalOcean runs backups, updates and failover for you. '
                         'You pay for that, and queries are not always faster.')},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Interview: many apps on one droplet, and a slow server',
            'goal': 'Explain how several apps share one droplet safely, and how you find out why a server is slow.',
            'points': [
                'Each app is its own Docker Compose stack. One reverse proxy (Caddy or Nginx) owns ports 80 '
                'and 443, gets the TLS certificates, and sends each domain to the right container.',
                'Only the proxy publishes ports. Apps and databases join a shared Docker network instead, with '
                'restart: unless-stopped, health checks, and memory limits so one app cannot starve the rest.',
                'Monitor: the metrics agent gives graphs, and alert policies email or Slack you on CPU, memory '
                'or disk (like disk above 80 percent). Add an uptime check for each site.',
                'Slow server? Check in order: load against vCPU count (uptime), CPU and disk wait (top), '
                'memory and swap (free -h), disk space (df -h), then which container (docker stats).',
                'Resize when the load is real and lasting. The droplet is off while it resizes. A CPU and RAM '
                'resize can be undone later; a disk resize is permanent.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    uptime                        # load average for 1, 5 and 15 minutes
                    nproc                         # vCPUs; a load above this means waiting
                    top -o %MEM                   # biggest processes; wa is time waiting on disk
                    free -h                       # memory and swap in use
                    df -h                         # disk space per filesystem
                    docker stats --no-stream      # CPU and memory per container
                    docker system df              # space used by images, volumes, build cache
                    journalctl -p err --since "1 hour ago"
                    dmesg -T | grep -i "out of memory"   # did the kernel kill a process?
                '''),
                'note': 'The order to check a slow droplet: load, CPU, memory, disk, then which container is the cause.',
            },
            'quiz': [
                {'q': ('A 2 vCPU droplet has a load average of 6 for an hour, and top shows wa near 40 percent. '
                       'What is the likely cause?'),
                 'options': ['Too little CPU power',
                             'Processes waiting on the disk',
                             'Wrong DNS records',
                             'The firewall dropping packets'],
                 'answer': 1,
                 'why': ('High wa means the CPU sits idle while it waits for the disk. '
                         'Look for a heavy query, a backup job or swap use.')},
                {'q': 'Why should app containers on a shared droplet not publish their own ports?',
                 'options': ['Docker ports skip ufw; only the proxy should face the internet',
                             'Docker allows only one published port per droplet',
                             'Published ports make the images bigger'],
                 'answer': 0,
                 'why': ('Each published port is a new door from the internet. '
                         'With one proxy there is one door to guard and log.')},
                {'q': 'You need more RAM for a month of exam marking, then less again. Which resize?',
                 'options': ['Disk, CPU and RAM',
                             'A new droplet in another region',
                             'CPU and RAM only, so you can go back down later'],
                 'answer': 2,
                 'why': ('A disk can grow but never shrink. '
                         'Leave the disk as it is and the resize can be undone.')},
            ],
        },
    ],
}
