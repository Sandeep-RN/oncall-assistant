# Multi-arch image (linux/amd64 + linux/arm64): the production node is an arm64
# A1, CI and laptops are amd64. A slim base keeps both small.
#
# The base is pinned by DIGEST (the multi-arch index, not one platform), so a
# rebuild cannot silently pick up a different image under the same tag. The tag
# is kept in front of the digest so a human can read what it is. Looked up
# 2026-11-22 with `docker buildx imagetools inspect python:3.14-slim`. A digest
# never updates itself: bump it deliberately (or with Dependabot's docker
# ecosystem) and let the Trivy gate in CI judge the new base.
#
# Python 3.14, not 3.15 like the link shortener: ONNX Runtime publishes no
# cp315 wheels yet (docs/adr/0001). Keep in step with python-version in
# ci.yml and target-version in pyproject.toml; move all three together.
FROM python:3.14-slim@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f

# Links the GHCR package to this repository (permissions, "Connected to repo").
LABEL org.opencontainers.image.source="https://github.com/Sandeep-RN/oncall-assistant"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

# Pull in Debian security fixes the base image has not caught up with yet (Trivy
# gate), as in the link shortener's image (demo #112, #187, #266). Scoped to the
# named packages so builds stay predictable. Delete a package once Trivy passes
# without it: retest by removing it and building. Needed on this digest:
#   libzstd1   CVE-2026-124851 (HIGH), fixed in 1.5.7+dfsg-1+deb13u1 (tested 2026-11-26)
#   zlib1g     CVE-2026-85091 (HIGH), fixed in 1:1.3.dfsg+really1.3.1-1+deb13u1 (tested 2026-11-26)
#   libssl3t64, openssl
#              CVE-2026-107494, CVE-2026-124709 (OpenSSL QUIC denial of service,
#              HIGH), fixed in 3.5.10-1~deb13u1; the base has 3.5.7-1~deb13u3
#              (found 2026-12-08). Remove both once the base image catches up.
#              Trivy also flags openssl-provider-legacy, but openssl depends on
#              the same version of it, so apt upgrades it without being named.
#   libc6, libc-bin
#              CVE-2026-136270 (HIGH, OUTPUT_CHARSET not sanitized), fixed in
#              2.41-12+deb13u6; the base has 2.41-12+deb13u4 (found 2026-12-10, #106).
#              Both come from the same glibc source, so name both.
# No version is pinned on purpose: --only-upgrade takes whatever the Debian
# security archive offers, so the line does not go stale.
# Runs as root, before USER, and leaves no apt lists.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade libzstd1 zlib1g libssl3t64 openssl libc6 libc-bin \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# pip is removed in the SAME layer as the install, so no layer keeps it. The
# base image's pip vendors its own copies of msgpack, setuptools and urllib3,
# and Trivy fails the build on their HIGH CVEs (demo #187). The app never runs
# pip. If the uninstall ever fails the build stops: a loud failure, never silent.
RUN pip install -r requirements.txt && pip uninstall -y pip

COPY app ./app

# The embedding model (about 130 MB) is baked into the image: nothing is
# downloaded at runtime (docs/adr/0001, ADR 0025). The script fetches a pinned
# Hugging Face revision and refuses any file whose sha256 differs, so a
# tampered download fails the build. It runs after pip is gone because it only
# needs the standard library plus numpy (imported by app.embed.model). The files
# land in /srv/models/..., where the loader looks by default (cwd is /srv).
# Trade-off: this layer is rebuilt when app/ changes, so each such build
# downloads the model again (a few seconds on a runner). Splitting it into its
# own stage would cache it, at the price of listing the files download.py
# imports; not worth it at this size.
RUN python -m app.embed.download

# Non-root with a numeric UID, so Kubernetes runAsNonRoot can verify it.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
USER 10001

# ONNX Runtime 1.32.0 ships a telemetry uploader (a Microsoft OneCollector endpoint). By default it
# resolves and connects to that host, and under a non-root user without a writable home it prints
# "Failed to persist telemetry device ID" at import. This variable is read at import time, so it
# stops both; the API call in app/embed/model.py runs too late for the warning (issue #87, ADR 0001).
ENV ORT_DISABLE_TELEMETRY=1

# uvicorn reads any of its options from UVICORN_* variables, so
# `docker run -e UVICORN_PORT=8080` changes the port. A command-line flag would
# override the variable, so none is passed.
ENV UVICORN_HOST=0.0.0.0 UVICORN_PORT=8000
EXPOSE 8000
CMD ["uvicorn", "app.main:app"]
