# Verifier image: same Python as the agent image, plus the hidden suite generator.
FROM python:3.13-slim-bookworm

COPY . /tests/
RUN chmod +x /tests/test.sh
