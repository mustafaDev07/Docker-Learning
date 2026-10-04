FROM python:3.12-slim

WORKDIR /app

# Copy requirements first so the pip install layer is cached
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
