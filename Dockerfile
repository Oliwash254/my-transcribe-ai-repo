FROM python:3.11-slim

WORKDIR /app

# 1. Create the secure non-root user first
RUN useradd -m -u 8888 appuser

# 2. Setup isolated paths in home directory of our safe user
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/home/appuser/venv \
    PATH="/home/appuser/venv/bin:$PATH"

# 3. Initialize the venv under the appuser directory & give them immediate ownership
RUN python -m venv $VIRTUAL_ENV && \
    chown -R appuser:appuser /app /home/appuser

# 4. Switch to our non-root user BEFORE installing packages
USER appuser

# 5. Install packages safely as appuser inside their own environment
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 6. Copy code files (Docker Desktop runs this with user ownership automatically)
COPY --chown=appuser:appuser . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
