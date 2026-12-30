# Docker Hardened Images: kostenlos, brauchen aber einmalig eine Anmeldung mit `docker login dhi.io`
FROM dhi.io/uv:0-debian13 AS uv

# Bauen: mit Shell und Paketverwaltung, landet nicht im fertigen Image
FROM dhi.io/python:3.12-debian13-dev AS build
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never
COPY --from=uv /usr/local/bin/uv /usr/local/bin/uv
WORKDIR /srv
COPY requirements.txt .
RUN uv venv --python python3.12 .venv && uv pip install -r requirements.txt

# Laufen: ohne Shell und apt (pip bringt das Basis-Image mit), als Benutzer nonroot (65532)
FROM dhi.io/python:3.12-debian13
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/srv/.venv/bin:$PATH
WORKDIR /srv
COPY --from=build /srv/.venv ./.venv
COPY main.py .
EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
