FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY FreshGuard-AI/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu \
        torch==2.6.0+cpu \
    && pip install --no-cache-dir -r requirements.txt
COPY FreshGuard-AI/backend/ .
COPY FreshGuard-AI/krishna/cnn_model.pt /krishna/cnn_model.pt
RUN if head -c 64 /krishna/cnn_model.pt | grep -q '^version https://git-lfs.github.com/spec/v1'; then \
        echo 'Git LFS checkpoint was not hydrated: /krishna/cnn_model.pt' >&2; exit 1; \
    fi

EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
