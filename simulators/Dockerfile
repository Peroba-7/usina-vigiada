FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/common

WORKDIR /app
COPY edge/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY common/ common/
COPY simulators/ simulators/

RUN useradd --uid 10001 --no-create-home sim
USER sim
EXPOSE 5020

CMD ["python", "simulators/inverter_sim.py"]
