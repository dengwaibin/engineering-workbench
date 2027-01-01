FROM python:3.11-slim
WORKDIR /app
COPY shared_kb_server.py /app/shared_kb_server.py
ENV SHARED_KB_DATA=/data \
    SHARED_KB_PORT=8790 \
    PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8790
CMD ["python", "shared_kb_server.py", "8790"]
