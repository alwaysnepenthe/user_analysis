FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

WORKDIR /app

RUN pip install --no-cache-dir cryptography fastapi uvicorn pandas numpy pymysql sqlalchemy

COPY backend /app/backend

EXPOSE 8000

CMD ["python", "-m", "backend.main"]
