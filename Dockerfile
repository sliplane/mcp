FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13.9@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d /uv /uvx /bin/

WORKDIR /app

# Copy dependency files first for better caching
COPY pyproject.toml uv.lock ./

COPY sliplane_guide.md sliplane_guide.md
COPY sliplane_preset_guide.md sliplane_preset_guide.md
COPY sliplane_presets.json sliplane_presets.json
COPY server_instructions.md server_instructions.md

# Install dependencies (locked to exact versions)
RUN uv sync --no-dev --frozen

# Copy application code
COPY main.py origin_lock.py preset_guide.py tool_annotations.py upstream_headers.py ./

# Run the application
CMD ["uv", "run", "main.py"]
