FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput

# The weekly search reads seven feeds in one request, so the timeout is long.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py setup_owner --content-only && exec gunicorn jobapi.wsgi --bind 0.0.0.0:8000 --workers 2 --threads 4 --timeout 600 --max-requests 1000 --max-requests-jitter 100"]
