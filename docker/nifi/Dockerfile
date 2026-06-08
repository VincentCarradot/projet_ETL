FROM apache/nifi:2.6.0

USER root

RUN if command -v apt-get >/dev/null 2>&1; then \
      apt-get update && \
      apt-get install -y --no-install-recommends python3 && \
      rm -rf /var/lib/apt/lists/*; \
    elif command -v microdnf >/dev/null 2>&1; then \
      microdnf install -y python3 && \
      microdnf clean all; \
    elif command -v dnf >/dev/null 2>&1; then \
      dnf install -y python3 && \
      dnf clean all; \
    else \
      echo "No supported package manager found to install python3" >&2; \
      exit 1; \
    fi

USER nifi

