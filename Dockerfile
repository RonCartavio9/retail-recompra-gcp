FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements_modelos.txt .
RUN pip install --no-cache-dir -r requirements_modelos.txt
COPY pipeline.py cargar_agregados.py ./
USER 10001
ENTRYPOINT ["python","pipeline.py"]
