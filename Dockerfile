FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY web web
# Dữ liệu được mount: docker run -p 8000:8000 -v /đường/dẫn/ai-merchant-revenue-assurance:/app/data/dataset truenet
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
