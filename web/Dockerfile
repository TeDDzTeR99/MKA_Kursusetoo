# Build context is the repo root: docker build -f web/Dockerfile .
FROM python:3.12-slim AS pictures
RUN pip install --no-cache-dir pillow==11.*
COPY web/tools/make_webp.py /make_webp.py
COPY MKA_KursuseToo/Images /src
RUN python /make_webp.py /src /img

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    ERW_DB=/data/elden_ring_weapons.db ERW_RESX=/data ERW_IMAGES=/data/img
WORKDIR /srv
COPY web/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --no-create-home erw
COPY web/app ./app
COPY MKA_KursuseToo/elden_ring_weapons.db MKA_KursuseToo/Properties/Resources.resx MKA_KursuseToo/Properties/Resources.et.resx /data/
COPY --from=pictures /img /data/img
USER erw
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
