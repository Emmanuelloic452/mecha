# Image multi-stage : les dependances sont construites une fois, l'image
# finale ne contient ni compilateur ni cache de build.
FROM python:3.12-slim AS build

ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Le service ne tourne jamais en root : si l'image est compromise, l'attaquant
# n'herite pas des droits du conteneur.
RUN useradd --create-home --shell /usr/sbin/nologin mecha
COPY --from=build /opt/venv /opt/venv

WORKDIR /app
COPY --chown=mecha:mecha mecha/ ./mecha/
COPY --chown=mecha:mecha api/ ./api/
COPY --chown=mecha:mecha dashboards/ ./dashboards/
COPY --chown=mecha:mecha configs/ ./configs/
COPY --chown=mecha:mecha scripts/ ./scripts/
COPY --chown=mecha:mecha notebooks/ ./notebooks/

USER mecha
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
