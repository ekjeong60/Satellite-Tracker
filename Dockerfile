# Use Python 3.13 on a lightweight Linux environment
FROM python:3.13-slim

# Configure Python runtime
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set application directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create non-root application user
RUN useradd --create-home appuser

USER appuser

# Expose application port
EXPOSE 8000

# Start production server
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120", "app:web"]