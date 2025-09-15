FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Set default PORT if not provided
ENV PORT=8000

# Expose the port (Railway will override PORT at runtime)
EXPOSE 8000

# Use the railway_start.py script to handle PORT environment variable properly
CMD ["python", "railway_start.py"]
