FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/common.py ./common.py
COPY services/payments/app.py ./app.py
EXPOSE 8003
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8003"]
