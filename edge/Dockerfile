# Imagem do coletor de borda. Multi-arch: roda em amd64 (PC) e arm64 (EG5120 / Raspberry Pi).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/common:/app/edge

WORKDIR /app
COPY edge/requirements.txt edge/requirements.txt
RUN pip install --no-cache-dir -r edge/requirements.txt

COPY common/ common/
COPY edge/ edge/

# Usuário sem privilégios: o gateway não precisa de root para ler Modbus TCP
RUN useradd --uid 10001 --no-create-home edge && mkdir -p /data && chown edge /data
USER edge
VOLUME ["/data"]

CMD ["python", "-m", "collector.main"]
