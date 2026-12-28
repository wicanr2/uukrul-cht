#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在容器裡開一台 Android 15 模擬器，裝上 APK，留著供 docker exec 操作（docs/spec/016 的驗收）。
#   tools/package/emulator.sh <apk> [語言 zh-TW] [寬 2400] [高 1080] [dpi 420]
#   docker exec uukrul-emu adb shell input tap 500 500
#   docker exec uukrul-emu adb exec-out screencap -p > x.png
#   docker stop uukrul-emu
# 開機流程沿用 kol 專案的 tools/android_emulator_lib.sh。需要 /dev/kvm，兩小時後自動關閉。
set -euo pipefail
if [[ "${1:-}" != inside ]]; then
    root="$(cd "$(dirname "$0")/../.." && pwd)" apk="$(realpath "${1:?apk}")"
    test -f "$apk" && test -c /dev/kvm && mkdir -p "$root/workplace/package/emu" "$root/workplace/package/avd"
    exec timeout 7200 docker run --rm --init --pull=never --name uukrul-emu --network none --device /dev/kvm --group-add "$(stat -c %g /dev/kvm)" \
        --memory 8g --cpus 4 --pids-limit 2048 --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" \
        -e HOME=/tmp -e ANDROID_USER_HOME=/avd/home -e ANDROID_AVD_HOME=/avd/avd -e ANDROID_EMULATOR_HOME=/avd/home \
        --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=1g" -v "$root/workplace/package/avd:/avd" -v "$root/tools/package:/tools:ro" -v "$root/workplace/package/emu:/out" -v "$apk:/app.apk:ro" \
        kol-android:1.26.7-ebiten2.9.9-sdk35-20261211-r1 bash /tools/emulator.sh inside "${2:-zh-TW}" "${3:-2400}" "${4:-1080}" "${5:-420}"
fi
locale=$2 width=$3 height=$4 dpi=$5
mkdir -p "$ANDROID_AVD_HOME" # 要七 GB 以上，放在磁碟上，結束時清掉
trap 'rm -rf /avd/avd /avd/home' EXIT
echo no | avdmanager create avd -n u -k "system-images;android-35;google_apis;x86_64" -d pixel_6 --force >/tmp/avd.log 2>&1
cfg=$ANDROID_AVD_HOME/u.avd/config.ini
sed -i -E '/^hw\.(lcd\.width|lcd\.height|lcd\.density|keyboard|ramSize|gpu\.enabled|gpu\.mode)=/d' "$cfg"
printf '%s\n' "hw.lcd.width=$height" "hw.lcd.height=$width" "hw.lcd.density=$dpi" hw.keyboard=yes hw.ramSize=4096 hw.gpu.enabled=yes \
    hw.gpu.mode=swiftshader_indirect >>"$cfg"
emulator -avd u -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics -gpu swiftshader_indirect -accel on -cores 4 -memory 4096 >/tmp/emulator.log 2>&1 &
booted() {
    for _ in $(seq 300); do
        [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]] && adb shell pm path android >/dev/null 2>&1 && return
        sleep 2
    done
    echo "模擬器沒有開起來" >&2; exit 1
}
adb start-server >/dev/null
timeout 300 adb wait-for-device; booted
adb root >/dev/null; sleep 3; timeout 120 adb wait-for-device
adb shell setprop persist.sys.locale "$locale"
adb shell settings put global hide_error_dialogs 1
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 1
adb reboot; sleep 10
timeout 300 adb wait-for-device; booted
# 導覽列的 overlay 晚一點才套上，那時已開的 Activity 會重建、GL context 遺失，所以等它套完
for _ in $(seq 60); do
    adb shell cmd overlay list 2>/dev/null | tr -d '\r' | grep '^\[x\] com.android.internal.systemui.navbar.gestural$' >/dev/null && break
    sleep 2
done
sleep 45
adb install -r /app.apk
# 「新裝了套件」的廣播送到時，系統會重建已經打開的 Activity，和上面一樣會遺失 GL context，所以等廣播送完
# 主機忙的時候，系統服務可能在這時重啟，指令會斷線。等它回來再等一次
for n in 1 2 3; do
    if timeout 600 adb shell am wait-for-broadcast-idle | tail -n 1; then break; fi
    ((n < 3)) || { echo "模擬器的系統服務一直重啟" >&2; exit 1; }
    echo "系統服務斷線，重等"; sleep 15; booted
done
sleep 20
echo ready >/out/state
wait
