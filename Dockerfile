FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Endereço da API oficial da Receita (calculadora-rtc-regime-regular).
# Dentro do container, "localhost" é o próprio container: aponte para o host
# (ex.: http://host.docker.internal:8080/api/calculadora) ou para outro container.
ENV RTC_BASE_URL=http://host.docker.internal:8080/api/calculadora

# O servidor fala MCP por stdio. Rode com -i.
ENTRYPOINT ["reforma-tributaria-mcp"]
