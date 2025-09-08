# Use a Python image with uv pre-installed
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS uv

# Set the working directory
WORKDIR /app

# Enable bytecode compilation
ENV UV_COMPILE_BYTECODE=1

# Copy from the cache instead of linking since it's a mounted volume
ENV UV_LINK_MODE=copy

# We first copy the project description to install dependencies
# This allows us to cache the dependencies layer
COPY src/summarize/pyproject.toml .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system .

# Then, add the rest of the project source code and install it
# Installing separately from its dependencies allows optimal layer caching
COPY src/summarize/src /app/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system --no-deps .


FROM python:3.12-slim-bookworm

WORKDIR /app

COPY --from=uv /usr/local/bin /usr/local/bin
COPY --from=uv /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages

# Place executables in the environment at the front of the path
ENV PATH="/app/.venv/bin:$PATH"
# Set the path for the persistent vector database
ENV CHROMA_DB_PATH="/app/chroma_data"

# when running the container, you can use a volume to persist the DB:
# docker run -v ./my_chroma_data:/app/chroma_data ...
ENTRYPOINT ["mcp-server-summarize"]
