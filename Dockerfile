FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY site site
COPY server.py .
USER 65532:65532
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
CMD ["python","server.py"]
