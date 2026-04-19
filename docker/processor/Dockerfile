FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

WORKDIR /app

RUN pip install --no-cache-dir cryptography pandas numpy pymysql sqlalchemy

COPY backend /app/backend

CMD ["python", "-m", "backend.processor"]
