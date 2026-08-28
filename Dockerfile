FROM python:3.12-slim

# WeasyPrint's rendering dependencies. Without these the app still runs;
# the PDF route falls back to a message telling the user to print from
# the browser.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfribidi0 \
      fonts-crosextra-carlito fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY docker-entrypoint.sh .
RUN chmod +x docker-entrypoint.sh && mkdir -p /srv/data
VOLUME ["/srv/data"]

ENV DPDP_DB=/srv/data/dpdp.db
# Free hosting platforms assign a port at runtime via $PORT. Falls back to
# 8000 when running locally or under docker compose.
ENV PORT=8000
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
