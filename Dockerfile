FROM python:3.12-slim

WORKDIR /app
COPY mcp/server.py /app/server.py

ENTRYPOINT ["python3", "/app/server.py"]
