FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 8000
CMD ["sh", "-ec", "test -n \"$SECRET_KEY\" && python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn kittygram_backend.wsgi:application --bind 0.0.0.0:8000 --access-logfile -"]
