"""Server commands: the Linux an engineer who runs his own Ubuntu box must know."""

TRACK = {
    'key': 'linux',
    'name': 'Server commands',
    'blurb': 'You run your own Ubuntu server, and interviewers expect the everyday commands and a calm order of checks when something breaks.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Files, folders and permissions',
            'goal': 'Move around a server, find things in files and read who may touch them.',
            'points': [
                'pwd shows where you are, cd moves you and cd - jumps back to the last folder. ls -la lists every file, hidden ones too, with owner, size and date.',
                'cp copies (cp -r for a folder), mv moves or renames, rm deletes. A server has no recycle bin, so read an rm -r line twice before you press Enter.',
                "find /var/log -name '*.log' -mtime -1 finds log files changed in the last day. grep -rn 'timeout' . searches inside files and prints the file and line number.",
                'less opens a big file page by page: / searches, q quits. tail -n 100 shows the end of a file, and tail -f keeps it open and prints new lines as they are written.',
                'ls -l shows rwx for owner, group and others. chmod 640 gives the owner read and write, the group read, others nothing. chown user:group changes the owner. sudo runs one command as root.',
            ],
            'example': {
                'lang': 'bash',
                'code': r'''cd /opt/myapp
ls -la
find . -name '*.env' -mtime -7
grep -rn 'DATABASE_URL' --include='*.py' .
tail -f logs/app.log
sudo chown deploy:deploy .env
sudo chmod 600 .env
ls -l .env
# -rw------- 1 deploy deploy 312 Dec  9 08:10 .env''',
                'note': 'Find recent env files, search the code, follow a log, then lock a secrets file so only its owner can read it.',
            },
            'quiz': [
                {'q': 'What does chmod 640 secrets.txt allow?',
                 'options': ['Everyone can read it, only the owner can write',
                             'The owner reads and writes, the group reads, others get nothing',
                             'The owner reads, the group writes, others can run it',
                             'Only root can open it'],
                 'answer': 1,
                 'why': 'The three digits are owner, group and others. 6 is read plus write, 4 is read, 0 is nothing.'},
                {'q': 'You want to see new lines of a log appear while you reload the page. Which command?',
                 'options': ['less app.log', 'cat app.log', 'tail -f app.log', 'head -n 50 app.log'],
                 'answer': 2,
                 'why': 'tail -f keeps the file open and prints each new line as it is written.'},
                {'q': "Which command finds every line that contains 'timeout' in all files under the current folder?",
                 'options': ['grep -rn timeout .', 'find . -name timeout', 'ls -R timeout', 'less timeout'],
                 'answer': 0,
                 'why': 'grep searches inside files, -r goes into subfolders and -n adds line numbers. find only matches file names.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Processes, memory, disk and load',
            'goal': 'See what the server is busy with and how much room it has left.',
            'points': [
                'ps aux lists every process with its user, CPU and memory. Narrow it down with grep: ps aux | grep gunicorn.',
                'top, or the friendlier htop, shows a live view sorted by CPU. In top, press M to sort by memory and q to quit.',
                'kill PID sends SIGTERM, a polite request that lets the program clean up. kill -9 PID sends SIGKILL, which cannot be refused. Use it only when SIGTERM fails.',
                'free -h shows memory. Read the available column, not free: Linux fills spare RAM with disk cache and gives it back when an app needs it. df -h shows disk use and du -sh a folder size.',
                'Load average is how many processes were running or waiting, averaged over 1, 5 and 15 minutes. Compare it with the CPU count from nproc: on 2 vCPUs, 2 is fully busy and 6 means work is queuing.',
            ],
            'example': {
                'lang': 'bash',
                'code': r'''uptime
#  10:42:01 up 21 days,  3:04,  1 user,  load average: 0.85, 0.70, 0.62
nproc
# 2
free -h
df -h /
sudo du -h -d 1 /var | sort -h | tail -5
ps aux --sort=-%cpu | head -5
kill 12345''',
                'note': 'Check load against the CPU count, then memory, disk and the top CPU users, and only then stop a process.',
            },
            'quiz': [
                {'q': 'On a 2 vCPU server the load average is 7.9, 7.5, 6.8. What does it tell you?',
                 'options': ['The server is idle',
                             'There is more work than 2 CPUs can do, and not just for a moment',
                             'Exactly 7 processes have crashed',
                             'Memory is 79 percent full'],
                 'answer': 1,
                 'why': 'Load counts processes running or waiting. All three numbers far above 2 means the queue has lasted, not just a spike.'},
                {'q': 'free -h shows 150 MB free but 3.1 GB available. Is the server short of memory?',
                 'options': ['Yes, only 150 MB is left',
                             'Yes, swap will fill in minutes',
                             'No, most of the used memory is cache that Linux gives back when apps need it'],
                 'answer': 2,
                 'why': 'Available is what apps can still get. Linux keeps spare memory busy as disk cache and frees it on demand.'},
                {'q': 'Why try kill PID before kill -9 PID?',
                 'options': ['SIGTERM lets the process close files and finish its work; SIGKILL stops it at once with no cleanup',
                             'kill -9 only works for root',
                             'kill -9 also deletes the program file',
                             'kill waits for the next reboot'],
                 'answer': 0,
                 'why': 'A program can handle SIGTERM, so gunicorn or Postgres shut down cleanly. SIGKILL can leave half written data.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Services, logs and scheduled jobs',
            'goal': 'Control a service with systemd, read its logs and run a job on a schedule.',
            'points': [
                'systemctl status nginx shows if a service runs, since when, and its last log lines. start, stop and restart act now. enable makes it start at boot, and enable --now does both.',
                "journalctl -u nginx reads one service's logs. Add -f to follow, --since '1 hour ago' to cut the time, -p err for errors and worse, and -b for this boot only.",
                'cron runs commands on a schedule with five fields: minute, hour, day of month, month, day of week. crontab -e edits your list. 0 2 * * * means every day at 02:00.',
                'A systemd timer is the modern way: a .service file says what to run and a .timer file says when. Its output lands in journalctl, and systemctl list-timers shows the next run.',
                'Your container watchdog follows this pattern: the timer fires, a small service runs the check and exits. When such a job misbehaves, read systemctl status and journalctl -u for its service.',
            ],
            'example': {
                'lang': 'text',
                'code': r'''# /etc/systemd/system/backup.service
[Unit]
Description=Nightly database backup
[Service]
Type=oneshot
ExecStart=/opt/scripts/backup.sh

# /etc/systemd/system/backup.timer
[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true
[Install]
WantedBy=timers.target

sudo systemctl daemon-reload
sudo systemctl enable --now backup.timer
systemctl list-timers backup.timer''',
                'note': 'A service that runs once and a timer that starts it every night at 02:00; Persistent=true runs a missed job after a reboot.',
            },
            'quiz': [
                {'q': 'You want a service to come back by itself after a reboot. Which command does that?',
                 'options': ['systemctl start app', 'systemctl restart app', 'systemctl enable app', 'systemctl status app'],
                 'answer': 2,
                 'why': 'enable hooks the unit into the boot targets. start only runs it now.'},
                {'q': 'How do you see only the last hour of logs from the docker service?',
                 'options': ["journalctl -u docker --since '1 hour ago'",
                             'systemctl logs docker',
                             'tail -f /etc/docker',
                             'cat /var/run/docker.sock'],
                 'answer': 0,
                 'why': '-u picks the unit and --since cuts the time window. systemctl has no logs command.'},
                {'q': 'When does the cron line 30 6 * * 1 run?',
                 'options': ['Every day at 06:30', 'At 06:30 every Monday', 'At minute 30 of every hour on the 6th', 'On 30 June at 01:00'],
                 'answer': 1,
                 'why': 'The fields are minute, hour, day of month, month, day of week. Day of week 1 is Monday.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Remote work and networking',
            'goal': 'Reach a server safely, move files and see what listens on which port.',
            'points': [
                'ssh-keygen -t ed25519 makes a key pair. The public half goes in ~/.ssh/authorized_keys on the server. The private half never leaves your laptop; give it a passphrase and load it once into ssh-agent.',
                'scp copies a file over ssh. rsync -avz copies only what changed, so it is the tool for backups and big folders. A trailing slash on the source copies the contents, not the folder itself.',
                'curl -I https://example.com shows only the response headers. curl -v also shows the TLS handshake and every header, which proves where a request fails.',
                'ss -tlnp lists listening TCP ports and the process on each. 0.0.0.0:8000 means open on every network card; 127.0.0.1:8000 means only this machine can reach it.',
                'ufw is the simple Ubuntu firewall: ufw allow, ufw enable, ufw status. Docker writes its own iptables rules, so a published container port can get past ufw. A cloud firewall in front catches that.',
            ],
            'example': {
                'lang': 'bash',
                'code': r'''ssh-keygen -t ed25519 -C "laptop"
ssh-copy-id deploy@203.0.113.10
ssh deploy@203.0.113.10
rsync -avz ./backups/ deploy@203.0.113.10:/srv/backups/
scp deploy@203.0.113.10:/var/log/syslog .
sudo ss -tlnp
curl -I https://example.com
sudo ufw allow OpenSSH
sudo ufw allow 80,443/tcp
sudo ufw enable
sudo ufw status verbose''',
                'note': 'Set up key login, copy files both ways, check open ports, then allow only ssh and the web ports.',
            },
            'quiz': [
                {'q': 'sudo ss -tlnp shows postgres on 0.0.0.0:5432. Why can that be a problem?',
                 'options': ['Postgres is not running',
                             'Port 5432 only works for local tests',
                             'It means the port is closed',
                             'Postgres accepts connections on every network card, the public one too'],
                 'answer': 3,
                 'why': '0.0.0.0 means all interfaces. Unless a firewall blocks it, anyone on the internet can try to log in.'},
                {'q': 'Which part of an ssh key pair do you put on the server?',
                 'options': ['The public key, in authorized_keys',
                             'The private key, in authorized_keys',
                             'Both keys',
                             'Neither, ssh keys stay on the laptop'],
                 'answer': 0,
                 'why': 'The server only needs the public key to check that you hold the private one. The private key stays with you.'},
                {'q': 'ufw has no rule for port 8000, yet a container started with -p 8000:8000 is reachable from the internet. Why?',
                 'options': ['ufw is switched off by Docker at boot',
                             'Docker adds its own iptables rules, and traffic to a published port takes a path ufw rules do not cover',
                             'The container uses UDP',
                             'ssh opened the port'],
                 'answer': 1,
                 'why': 'Docker forwards the traffic to the container before ufw input rules see it. Publish to 127.0.0.1 or filter with a cloud firewall.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'The site is down or slow: what you check',
            'goal': 'Answer the classic outage question with a calm order of checks.',
            'points': [
                'Start from outside. Is it down for everyone? curl the site and note what you get: no answer, 502, 504 or just slow. Then ssh in and run uptime for load and how long the box has been up.',
                "Then resources, in order: df -h for a full disk, free -h for memory, top for a process at 100% CPU. sudo journalctl -k | grep -i 'out of memory' shows if the kernel killed a process.",
                'Then the app: systemctl status or docker ps for stopped or restarting containers, then the logs with journalctl -u or docker logs --tail 100. Is it listening where the proxy expects? ss -tlnp.',
                'Fix the cause, not only the sign. Disk full: old logs, docker image prune, journalctl --vacuum-size. Out of memory: find the hungry process and cap it. 100% CPU: find the request or job behind it.',
                'Finish like an owner: what users were told, what you changed, and which alert or limit stops it next time. Interviewers listen for order and calm, not one magic command.',
            ],
            'example': {
                'lang': 'bash',
                'code': r'''curl -sS -o /dev/null -w '%{http_code} %{time_total}s\n' https://example.com
uptime
df -h
free -h
top -b -n 1 | head -15
sudo journalctl -k --since '1 hour ago' | grep -i 'out of memory'
docker ps --format '{{.Names}} {{.Status}}'
docker logs --tail 100 app
journalctl -p err --since '1 hour ago'
sudo ss -tlnp''',
                'note': 'The first five minutes: from outside, then resources, then the app and its logs.',
            },
            'quiz': [
                {'q': 'Postgres stopped writing and the app fails on every save. What is the first quick check?',
                 'options': ['Reboot the server', 'Reinstall Postgres', 'df -h to see if the disk is full', 'Add more gunicorn workers'],
                 'answer': 2,
                 'why': 'A full disk stops a database from writing at once. df -h answers it in a second.'},
                {'q': "A container keeps restarting and the kernel log shows 'Out of memory: Killed process'. What happened?",
                 'options': ['The disk is full',
                             'The server ran out of RAM and the kernel killed the process to save the system',
                             'Docker has a bug',
                             'The CPU overheated'],
                 'answer': 1,
                 'why': 'That is the OOM killer. Find what uses the memory, set a limit, or add RAM or swap.'},
                {'q': 'One gunicorn worker sits at 100% CPU for minutes. What is the best next step?',
                 'options': ['Restart the server and move on',
                             'Delete old logs to free space',
                             'Turn off the firewall',
                             'Find which request or job it runs from the logs, then fix that code or query'],
                 'answer': 3,
                 'why': 'A restart hides the problem until it comes back. The slow request or query is the real cause.'},
            ],
        },
    ],
}
