FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv export --frozen --no-dev --no-emit-project -o req.txt \
    && uv pip install --system --no-cache -r req.txt && rm req.txt
COPY kit kit
COPY customer customer
RUN useradd --system --no-create-home app
USER app
