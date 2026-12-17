# The Django back end (API, agent and admin), run by gunicorn.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# the admin's CSS and JS, collected for WhiteNoise. The key here is only for
# this build step; the real one comes from .env when the container runs.
RUN DJANGO_DEBUG=false DJANGO_SECRET_KEY=build-only DJANGO_ALLOWED_HOSTS=build \
    python manage.py collectstatic --noinput

# don't run as root
RUN useradd --create-home app && chown -R app /app
USER app

EXPOSE 8000
# bring the database up to date, then serve
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi"]
