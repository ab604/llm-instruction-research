# The Python image's agent, plus command-line tools for sequencing data. Build
# claude.Dockerfile first. Debian pins the versions: subread 2.0.3 and samtools 1.16.
FROM agentprobe-claude
RUN apt-get update \
 && apt-get install -y --no-install-recommends samtools subread \
 && rm -rf /var/lib/apt/lists/*
