# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 測中文輸入用：虛擬顯示器裡跑真正的 ibus 與拼音輸入法（tools/keytest.sh ibus）。
#   docker build -t uukrul-ime:r1 -f tools/docker/ime.Dockerfile tools/docker
FROM kol-platform-verify:1.26.7-ebiten2.9.9-20261209-r2
USER root
RUN apt-get update && apt-get install -y --no-install-recommends ibus ibus-libpinyin dbus-x11 x11-xserver-utils dconf-cli \
    && rm -rf /var/lib/apt/lists/*
# ibus 的 X 服務不接受 C.UTF-8。zh_TW.UTF-8 另存一份，供沒有語系資料的映像掛載（LOCPATH）。
RUN apt-get update && apt-get install -y --no-install-recommends locales \
    && mkdir -p /locale && localedef --no-archive -i zh_TW -f UTF-8 /locale/zh_TW.UTF-8 \
    && rm -rf /var/lib/apt/lists/*
