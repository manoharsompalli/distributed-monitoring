
FROM --platform=$BUILDPLATFORM python:3.10-alpine AS builder

WORKDIR /app

COPY requirements.txt .
RUN apk update && apk add --no-cache \
    gcc \
    musl-dev \
    linux-headers \
    python3-dev \
    libffi-dev \
    build-base \
    curl

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "app.py"]



#FROM builder as dev-envs
#
#RUN apk update && apk add git
#
#RUN addgroup -S docker && adduser -S --shell /bin/bash --ingroup docker vscode
## install Docker tools (cli, buildx, compose)
#COPY --from=gloursdocker/docker / /