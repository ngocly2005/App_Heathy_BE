FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
ENV ENVIRONMENT=production FOOD_MEDIA_DIR=/data/food CORS_ORIGINS=[]
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install -r requirements.txt
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
# Railway volumes are root-owned. Deliberately use the image's default UID;
# startup probes writability. No privileged container/host mounts are required.
EXPOSE 8000
CMD ["python", "-m", "app.deploy"]
