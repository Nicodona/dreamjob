"""Docker: images, Dockerfiles, volumes, networks and Compose, up to interview level."""

TRACK = {
    'key': 'docker',
    'name': 'Docker',
    'blurb': 'Every app on your server runs in Docker Compose, and DevOps flavoured interviews check that you know why it works, not only that it does.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Images and containers',
            'goal': 'Say clearly what an image is, what a container is, and how they relate.',
            'points': [
                'An image is a read only package: a small filesystem plus the command to run. A container is a running copy of an image with its own thin writable layer on top.',
                'One image can start many containers. Remove a container and its writable layer goes with it, so data that must live goes in a volume.',
                'docker pull fetches an image, docker run starts a container, docker ps lists running ones and docker ps -a shows stopped ones too.',
                'Tags name versions: postgres:17 and postgres:17-alpine are different images. latest is only a default tag, not a promise of anything. Pin a version in production.',
                'docker logs name shows what the main process printed. docker exec -it name sh opens a shell inside a running container.',
            ],
            'example': {
                'lang': 'bash',
                'code': r'''docker pull nginx:1.27-alpine
docker run -d --name hello -p 8080:80 nginx:1.27-alpine
docker ps
curl -I http://localhost:8080
docker logs hello
docker exec -it hello sh
docker stop hello
docker rm hello
docker images''',
                'note': 'Pull an image, start a container from it, look inside, then remove the container while the image stays.',
            },
            'quiz': [
                {'q': 'A container wrote files inside itself, not in a volume. You remove the container. What happens to the files?',
                 'options': ['They are saved into the image', 'They are gone with the container', 'They move to a volume', 'Docker keeps them for 30 days'],
                 'answer': 1,
                 'why': 'The writable layer belongs to the container. Anything that must survive goes in a volume.'},
                {'q': 'Which sentence describes an image and a container best?',
                 'options': ['An image is a template; a container is a running instance of it',
                             'They are two names for the same thing',
                             'A container is the file you build; an image is the running process',
                             'An image is a virtual machine disk'],
                 'answer': 0,
                 'why': 'You build or pull an image once and start as many containers from it as you need.'},
                {'q': 'Why pin postgres:17 instead of postgres:latest?',
                 'options': ['latest is slower',
                             'Docker refuses latest in production',
                             'latest can jump to a new major version on the next pull, and the old data files will not start on it'],
                 'answer': 2,
                 'why': 'A major Postgres upgrade needs a dump and restore or pg_upgrade. Pinning means you choose when that happens.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Writing a Dockerfile',
            'goal': 'Write a small Dockerfile that builds fast because it uses the layer cache well.',
            'points': [
                'FROM picks the base image. WORKDIR sets the folder. COPY brings files in. RUN runs a command at build time. CMD is the default command when a container starts.',
                'Each instruction makes a layer. Docker reuses a cached layer until something it depends on changes, then rebuilds that layer and every one after it.',
                'So copy requirements.txt and install packages first, then copy the code. A code change then reuses the slow pip install layer from the cache.',
                'A .dockerignore keeps .git, .env, venv and node_modules out of the build. Builds get faster and secrets stay out of the image.',
                'Write CMD in exec form, CMD ["gunicorn", "app.wsgi"], so gunicorn gets the stop signal directly. The shell form runs it under sh, which may not pass the signal on and makes every stop slow.',
            ],
            'example': {
                'lang': 'text',
                'code': r'''# Dockerfile
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "myproject.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]

# .dockerignore
.git
.env
venv/
__pycache__/
node_modules/''',
                'note': 'Requirements go in before the code, so a code change reuses the cached pip layer; .dockerignore keeps secrets and junk out.',
            },
            'quiz': [
                {'q': 'You change one line in views.py and rebuild with the Dockerfile above. Which steps run again?',
                 'options': ['Every step from FROM', 'pip install and everything after it', 'Only COPY . . and the steps after it', 'Nothing, Docker ignores code changes'],
                 'answer': 2,
                 'why': 'The layers before COPY . . did not change, so they come from the cache. Only the code copy and later steps rerun.'},
                {'q': 'What is the difference between RUN and CMD?',
                 'options': ['RUN runs while the image is built; CMD is what the container runs when it starts',
                             'They do the same thing',
                             'CMD runs while the image is built; RUN runs at start',
                             'RUN is only for Windows images'],
                 'answer': 0,
                 'why': 'RUN output is saved in a layer of the image. CMD is only a default command stored for later.'},
                {'q': 'Why put .env in .dockerignore?',
                 'options': ['It makes the container start faster',
                             'Otherwise COPY . . bakes your secrets into a layer that anyone with the image can read',
                             'Docker cannot read .env files',
                             'Compose refuses to start without it'],
                 'answer': 1,
                 'why': 'A file in a layer stays in the image, even if a later step deletes it. Pass secrets at run time instead.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Volumes and networks',
            'goal': 'Keep data safe across rebuilds and let containers find each other by name.',
            'points': [
                'A named volume is storage Docker manages, like pgdata:/var/lib/postgresql/data. It survives rebuilds and docker compose down. Only down -v or docker volume rm deletes it.',
                'A bind mount maps a host folder into the container, like ./media:/app/media. Use it for config files and uploads you want to see on the host. The host path and its permissions must be right.',
                'Containers on the same user defined network reach each other by name. The app connects to postgres:5432, not an IP, because Docker runs a small DNS server for that network.',
                'Compose makes one network per project, so every service in a file can talk. To reach containers in other stacks, like one Caddy in front of many apps, join a shared external network.',
                'If two stacks put a service called db on the same shared network, that name points at both. Give services on a shared network clear, unique names.',
            ],
            'example': {
                'lang': 'yaml',
                'code': r'''services:
  app:
    build: .
    volumes:
      - ./media:/app/media
    networks: [default, proxy]
  postgres:
    image: postgres:17
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:
networks:
  proxy:
    external: true
    name: caddy_net''',
                'note': 'The database keeps its data in a named volume; the app also joins the outside network the proxy is on.',
            },
            'quiz': [
                {'q': 'You run docker compose down, then docker compose up -d. What happens to the pgdata named volume?',
                 'options': ['It is deleted with the containers',
                             'It is emptied but kept',
                             'It stays with all the data, because down does not remove volumes without -v'],
                 'answer': 2,
                 'why': 'Named volumes outlive containers. Only down -v or docker volume rm removes them.'},
                {'q': 'Inside the app container, which host name reaches the postgres service from the same Compose file?',
                 'options': ['localhost', 'postgres', '127.0.0.1', 'The server public IP'],
                 'answer': 1,
                 'why': 'Compose services share a network with built in DNS, so the service name resolves. localhost inside a container is the container itself.'},
                {'q': 'When is a bind mount a better choice than a named volume?',
                 'options': ['When you need to edit or read the files from the host, like a config file',
                             'For the Postgres data folder on every server',
                             'When you want Docker to manage the storage for you',
                             'Never'],
                 'answer': 0,
                 'why': 'A bind mount shows a host path you control. For database data, a named volume is the usual, simpler choice.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Docker Compose for a real app',
            'goal': 'Run a whole stack from one file and start it in the right order.',
            'points': [
                'compose.yaml (or docker-compose.yml) lists services, each with an image or a build, env, volumes and a restart policy. docker compose up -d --build rebuilds what changed and runs it in the background.',
                'depends_on alone only waits for the other container to start, not to be ready. Give the database a healthcheck and use condition: service_healthy so the app waits for real.',
                'env_file: .env loads variables into the container. ${VAR} in the YAML is filled in by Compose from a .env file next to the compose file. Keep .env out of git.',
                'restart: unless-stopped brings a container back after a crash or a reboot, but leaves it down if you stopped it yourself. always also starts it again when Docker restarts, even after a manual stop.',
                'docker compose logs -f app follows one service, ps shows state and health, exec app sh opens a shell. docker compose down removes the containers but keeps named volumes.',
            ],
            'example': {
                'lang': 'yaml',
                'code': r'''services:
  app:
    build: .
    env_file: .env
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
  postgres:
    image: postgres:17
    env_file: .env
    restart: unless-stopped
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER}"]
      interval: 10s
volumes: {pgdata: {}}''',
                'note': 'The app starts only after pg_isready says Postgres accepts connections; $$ stops Compose from filling in the variable itself.',
            },
            'quiz': [
                {'q': 'With only depends_on: [postgres], why can Django still fail on its first query?',
                 'options': ['Compose ignores depends_on',
                             'Postgres needs a reboot first',
                             'Django reads depends_on twice',
                             'depends_on waits for the container to start, not for Postgres to accept connections'],
                 'answer': 3,
                 'why': 'Postgres takes a few seconds to get ready after the container starts. A healthcheck with service_healthy closes that gap.'},
                {'q': 'What does docker compose up -d --build do?',
                 'options': ['Builds images that changed, recreates the containers that need it, and runs them in the background',
                             'Deletes all volumes and starts fresh',
                             'Only pulls images from the registry',
                             'Starts containers in the foreground with logs'],
                 'answer': 0,
                 'why': '--build rebuilds images, -d detaches. Containers whose image or config did not change are left running.'},
                {'q': 'You stop a container with docker compose stop app, then the server reboots. It has restart: unless-stopped. What happens?',
                 'options': ['It starts again', 'It stays stopped', 'Compose deletes it'],
                 'answer': 1,
                 'why': 'unless-stopped respects a manual stop, even across a reboot. restart: always would start it again.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Small, safe images and how a deploy works',
            'goal': 'Talk about image size, security, limits and deploys like someone who runs them.',
            'points': [
                'Start from a slim base and use a multi stage build: build the React bundle or compile code in one stage, then copy only the result into a small final stage. Build tools never ship.',
                'Run as a non root user (USER app). Keep secrets out of the image and pass them at run time as env vars or Compose secrets, because anyone who pulls the image can read every layer.',
                'Set limits so one container cannot starve the rest: mem_limit and cpus in Compose. Without a memory limit, a leak eats the host until the kernel kills something.',
                'A deploy: build the new image, replace the container, run migrations, check health. up -d stops the old container before the new one starts, so there is a short gap. Two replicas behind a proxy hide it.',
                'Container vs virtual machine: a container shares the host kernel and is fenced off with namespaces and cgroups, so it starts in seconds. A VM boots its own kernel: heavier, but more strongly isolated.',
            ],
            'example': {
                'lang': 'text',
                'code': r'''FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=web /web/build ./frontend_build
RUN useradd --create-home app
USER app
CMD ["gunicorn", "myproject.wsgi:application", "--bind", "0.0.0.0:8000"]''',
                'note': 'Node builds the React files in the first stage; the final image holds only Python, the app and the built files, and runs as a normal user.',
            },
            'quiz': [
                {'q': 'Why does a multi stage build make the final image smaller?',
                 'options': ['Only what you copy from the build stage reaches the final image; compilers and node_modules stay behind',
                             'It compresses every layer twice',
                             'It turns off the layer cache',
                             'It removes the base image'],
                 'answer': 0,
                 'why': 'Each FROM starts fresh. The last stage is the image you ship, and it holds only what you copied into it.'},
                {'q': 'A Dockerfile has RUN rm .env right after COPY . . Is the secret gone from the image?',
                 'options': ['Yes, it was deleted',
                             'No, it still sits in the COPY layer and can be pulled out',
                             'Yes, if the base image is slim'],
                 'answer': 1,
                 'why': 'Layers stack, so a later delete only hides the file. Keep it out with .dockerignore and pass secrets at run time.'},
                {'q': 'An interviewer asks how a container differs from a virtual machine. Which answer is right?',
                 'options': ['A container has its own kernel; a VM shares the host kernel',
                             'There is no real difference',
                             'A container shares the host kernel and is isolated by namespaces and cgroups; a VM boots its own kernel',
                             'A container can only run on Linux laptops'],
                 'answer': 2,
                 'why': 'Sharing the kernel makes containers light and fast to start. A VM pays for its own kernel with more memory and boot time.'},
            ],
        },
    ],
}
