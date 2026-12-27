# The Python image's agent, plus R. Build claude.Dockerfile first.
FROM agentprobe-claude AS agent

FROM rocker/r-ver:4.6.2
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git ripgrep \
 && rm -rf /var/lib/apt/lists/*
# rocker pins R packages to a dated snapshot, so rebuilding gives the same versions.
RUN install2.r --error --skipinstalled --ncpus 4 \
      covr devtools dplyr lintr styler testthat tibble \
 && rm -rf /tmp/downloaded_packages
# Needed when packages load, which their prebuilt versions do not say.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libgit2-1.9 libuv1 libwebpmux3 \
 && rm -rf /var/lib/apt/lists/*
# In its own step, so that adding it left the packages above as they were.
RUN install2.r --error --skipinstalled pROC && rm -rf /tmp/downloaded_packages
COPY --from=agent /usr/local/bin/claude /usr/local/bin/claude
ENV DISABLE_AUTOUPDATER=1
WORKDIR /work
