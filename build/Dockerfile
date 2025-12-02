# syntax=docker/dockerfile:1

FROM python:3.11-slim-trixie

ARG SERVICE
ARG RUN_CMD
ENV RUN_CMD_ENV=${RUN_CMD}

RUN groupadd -g 1000 eo4eu && \
    useradd -u 1000 -g 1000 -m eo4eu

WORKDIR /app

COPY ${SERVICE}/requirements.txt requirements.txt
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

COPY src src
COPY tests tests

RUN chown -R eo4eu:eo4eu /app

USER eo4eu

CMD ["sh", "-c", "${RUN_CMD_ENV}"]
