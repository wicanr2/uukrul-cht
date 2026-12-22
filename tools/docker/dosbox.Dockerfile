# 原版對拍用：DOSBox 加虛擬顯示器、送鍵與截圖工具。
#   docker build -t uukrul-dosbox:r1 -f tools/docker/dosbox.Dockerfile tools/docker
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends dosbox xvfb xdotool imagemagick \
 && rm -rf /var/lib/apt/lists/*
