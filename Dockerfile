FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y curl unzip && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN reflex init

EXPOSE 8000
CMD ["reflex", "run", "--env", "prod", "--backend-port", "8000", "--frontend-port", "8000"]
