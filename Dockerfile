FROM python:3.12-slim

# Avoid .pyc files and ensure output is unbuffered
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install minimal OS packages (can be extended later if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY webapp.py .
COPY scaner2.py .
COPY analyzer.py .
COPY extract.py .
COPY Scaner.py .
COPY templates ./templates
COPY static ./static

# Ensure journeys directory exists inside container
RUN mkdir -p /app/journeys

# Journeys will typically be mounted as a volume from the host
VOLUME ["/app/journeys"]

EXPOSE 5020

# Environment for flask run
ENV FLASK_APP=webapp:create_app \
    FLASK_RUN_HOST=0.0.0.0 \
    FLASK_RUN_PORT=5020

# NOTE:
# scaner2.py and other desktop automation tools depend on a real GUI/desktop
# and Windows-specific APIs. They are included in the image so the codebase is
# complete, but creating new journeys via the GUI mapping tool must still run
# on a Windows desktop, not inside this container.

CMD ["flask", "run", "--host=0.0.0.0", "--port=5020"]

