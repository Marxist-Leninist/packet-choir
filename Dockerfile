FROM python:3.12-slim
WORKDIR /app
COPY choir.py index.html ui.js ui.css ./
USER 65532:65532
ENV CHOIR_HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=2s CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=1).close()"]
CMD ["python","-u","choir.py"]
