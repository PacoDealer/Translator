FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# PORT is injected by Cloud Run; DISPLAY_UI=false prevents browser launch in containers
ENV DISPLAY_UI=false
CMD ["sh", "-c", "python ui/app.py"]
