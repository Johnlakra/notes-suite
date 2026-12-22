FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY LICENSE alembic.ini ./
COPY alembic alembic
COPY app app
RUN useradd --create-home likhta && mkdir data && chown likhta data
USER likhta
VOLUME /srv/data
EXPOSE 5264
HEALTHCHECK CMD python -c "import urllib.request as r; r.urlopen('http://127.0.0.1:5264/health')"
CMD ["python", "-m", "app", "--host", "0.0.0.0", "--trusted-proxy", "*"]
