# Use the suggested base image
FROM python:3.9-slim

# Set environment variables to prevent Python writing pyc files and buffering output
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Copy requirements and install python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy input dataset, configuration, and execution script
COPY data.csv .
COPY config.yaml .
COPY run.py .

# Define default execution command matching the required CLI structure
CMD ["python", "run.py", "--input", "data.csv", "--config", "config.yaml", "--output", "metrics.json", "--log-file", "run.log"]
