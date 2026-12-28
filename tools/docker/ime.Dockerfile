# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 測中文、日文與韓文輸入用：虛擬顯示器裡跑真正的 ibus，與 Ubuntu 24.04 桌面同一組套件（tools/keytest.sh ime）。
#   docker build -t uukrul-ime:r3 -f tools/docker/ime.Dockerfile tools/docker
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ibus ibus-chewing ibus-libpinyin ibus-table ibus-table-cangjie5 ibus-mozc ibus-hangul dbus-x11 dconf-cli gsettings-desktop-schemas \
        xvfb xdotool x11-utils x11-xserver-utils imagemagick xxd locales procps \
        libgl1 libgl1-mesa-dri libglx-mesa0 libegl1 libxcursor1 libxi6 libxinerama1 libxrandr2 libxxf86vm1 libasound2t64 \
    && rm -rf /var/lib/apt/lists/*
# ibus 的 X 服務不接受 C.UTF-8。zh_TW.UTF-8 另存一份，供沒有語系資料的映像掛載（LOCPATH）。
RUN mkdir -p /locale && localedef --no-archive -i zh_TW -f UTF-8 /locale/zh_TW.UTF-8
