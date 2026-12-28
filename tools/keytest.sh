#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在虛擬顯示器開遊戲視窗，用 xdotool 送真正的 X11 鍵盤事件，走一次開機、移動、存檔、離開。
#   tools/keytest.sh            截圖與紀錄在 workplace/keytest/
#   tools/keytest.sh ime [chewing|libpinyin|table:cangjie5]
#                               改測中文隊員名，截圖在 workplace/keytest-<輸入法>/。
#                               由真正的 ibus 打字，不指定就是新酷音，要先建 tools/docker/ime.Dockerfile 的映像
#   tools/keytest.sh ui         改測工具列：用滑鼠切換語言、開作弊選項，重開後沿用。截圖在 workplace/keytest-ui/
# 全部通過才回 0。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
mode=play out=keytest image=kol-platform-verify:1.26.7-ebiten2.9.9-20261209-r2 lang=(-e LC_ALL=C.UTF-8)
if [[ "${1:-}" == ime ]]; then # ibus 的 X 服務不接受 C.UTF-8
    engine="${2:-chewing}"
    case "$engine" in chewing | libpinyin | table:cangjie5 | mozc-jp | hangul) ;; *) echo "沒有測試 $engine 的打法" >&2; exit 2 ;; esac
    mode="ime $engine" out="keytest-${engine#table:}" image=uukrul-ime:r3 lang=(-e LOCPATH=/locale -e LC_ALL=zh_TW.UTF-8)
    shift $#
elif [[ "${1:-}" == ui ]]; then
    mode=ui out=keytest-ui
    test -d "$work/text-zh-CN" || { echo "缺簡體譯文，先跑 tools/run.sh simplify" >&2; exit 1; }
    lang+=(-v "$work/text-zh-CN:/text-zh-CN:ro" -v "$root/text/ja:/text-ja:ro" -v "$root/text/ko:/text-ko:ro")
    shift
fi
if [[ "${1:-}" != inside ]]; then
    test -x "$work/bin/uukrul-play" && test -f "$work/font/uukrul-zh-TW.golemfnt" && test -d "$work/original/drkhrtuu"
    rm -rf "$work/$out" && mkdir -p "$work/$out"
    printf 'player:x:%s:%s::/tmp:/bin/bash\n' "$(id -u)" "$(id -g)" >"$work/$out/passwd" # dbus 要查得到使用者
    test -f "$work/$out/passwd"
    exec timeout 420 docker run --rm --init --pull=never --name "uukrul-$out-$$" --network none --memory 2g --cpus 4 \
        --pids-limit 256 --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp \
        -v "$work/bin:/app:ro" -v "$work/original/drkhrtuu:/orig:ro" -v "$root/text:/text:ro" -v "$work/font:/font:ro" \
        -v "$root/tools:/tools:ro" -v "$work/$out:/out" -v "$work/$out/passwd:/etc/passwd:ro" "${lang[@]}" --entrypoint bash \
        "${UUKRUL_X_IMAGE:-$image}" /tools/keytest.sh inside $mode
fi

# 以下在容器內。
export DISPLAY=:9
mkdir -p /tmp/fb
Xvfb :9 -screen 0 1300x850x24 -fbdir /tmp/fb >/dev/null 2>&1 &
sleep 1
if [[ "${2:-}" == ime ]]; then # 開輸入法
    export XMODIFIERS=@im=ibus XDG_RUNTIME_DIR=/tmp/run
    mkdir -m 700 /tmp/run
    eval "$(dbus-launch --sh-syntax)"
    # 日文與韓文的引擎一開始是英數模式，改成直接打假名與韓文
    mkdir -p "$HOME/.config/mozc"
    cat >"$HOME/.config/mozc/ibus_config.textproto" <<'MOZC'
engines {
  name : "mozc-jp"
  longname : "Mozc"
  layout : "default"
  layout_variant : ""
  layout_option : ""
  rank : 80
}
active_on_launch: True
MOZC
    dconf write /org/freedesktop/ibus/engine/hangul/initial-input-mode "'hangul'"
    ibus-daemon --xim --daemonize --replace --panel=disable 2>/out/ibus.log
    for _ in $(seq 40); do ibus list-engine 2>/dev/null | grep -q " $3 " && break; sleep 0.25; done
    # 視窗只在開啟時接一次輸入法，所以要等 X 服務登記好才開遊戲
    for _ in $(seq 60); do xprop -root XIM_SERVERS 2>/dev/null | grep -q ibus && break; sleep 0.25; done
    xprop -root XIM_SERVERS | grep -q ibus || { echo "失敗：ibus 的 X 服務沒有起來" >&2; exit 1; }
fi
launch() {
    /app/uukrul-play -original /orig -text /text -font /font/uukrul-zh-TW.golemfnt -audio=false -save /out/save -party hobbit 2>>/out/play.log &
    game=$! win=""
    for _ in $(seq 60); do win="$(xdotool search --name Uukrul 2>/dev/null | head -1 || true)"; [[ -n "$win" ]] && break; sleep 0.3; done
    xdotool windowfocus "$win"
}
save=/out/save/HOBBIT.IMG
launch
fail() { echo "失敗：$1" >&2; import -window root /out/fail.png; exit 1; }
sum() { cksum </tmp/fb/Xvfb_screen0; } # 直接讀畫面記憶體；用截圖工具取樣，機器忙時一次要將近一秒
shot() { import -window "$win" "/out/$1.png"; }
# act：送一個鍵，或 @x,y 用滑鼠點視窗裡的一點。游標點完就移開
act() {
    if [[ "$1" != @* ]]; then xdotool key "$1"; return; fi
    local at=${1:1}
    xdotool mousemove --window "$win" "${at%,*}" "${at#*,}" mousedown 1
    sleep 0.2 # 引擎每次更新才看一次滑鼠，按下與放開要隔開
    xdotool mouseup 1
}
# changes <鍵> <取樣次數>：按一次，等畫面改變，而且連續四次取樣都相同。一直沒變就回 1。
# 機器忙時，載入中的空白畫面會停一陣子，所以不能一變就算數。
changes() {
    local before now last="" same=0
    before="$(sum)"
    act "$1"
    for _ in $(seq "$2"); do
        sleep 0.25
        now="$(sum)"
        if [[ "$now" == "$last" ]]; then same=$((same + 1)); else same=0; fi
        if [[ "$now" != "$before" ]] && ((same >= 3)); then return 0; fi
        last="$now"
    done
    return 1
}
# settle：等畫面連續兩秒不變，整頁都畫完。
settle() {
    local now last="" same=0
    for _ in $(seq 160); do
        now="$(sum)"
        if [[ "$now" == "$last" ]]; then same=$((same + 1)); else same=0; fi
        ((same >= 12)) && return 0
        last="$now"
        sleep 0.25
    done
    fail "畫面一直在變"
}
press() { changes "$1" 120 || fail "按 $1 之後畫面沒有變（$2）"; }
# 片頭會自己往下跑，要按幾次空白鍵不一定。標題選單不理空白鍵，按了沒有反應就是到了。
title() {
    for _ in 1 2 3 4 5 6; do changes space 40 || return 0; done
    fail "一直沒有到標題選單"
}
engine() { # 切輸入法。ibus engine 成功時也可能回 1，所以看結果
    ibus engine "$1" 2>/dev/null || true
    sleep 1
    [[ "$(ibus engine 2>/dev/null)" == "$1" ]] || fail "切不到輸入法 $1"
}
at() { od -An -tu1 -j"$1" -N1 "$save" | tr -d ' '; }

sleep 3
title; shot 1-title
if [[ "${2:-}" == ime ]]; then
    press u "工具程式"
    press 1 "改名畫面"; sleep 1
    engine "$3"
    sleep 1
    names=/out/save/uukrul-names.tsv
    open_field() { [[ ! -s "$names" ]] || fail "$1 就把名字送出了：$(cat "$names")"; }
    # 組字時遊戲畫面不變。字送進欄位才會變，所以一律等畫面變了才做下一步；機器忙的時候要好幾秒。
    case "$3" in
    libpinyin)
        want='\p{Han}{3}' alias=Fuluoduo
        xdotool type --delay 150 fuluoduo; sleep 1; press space "選第一個候選詞"; shot 2-typed
        # 組字到一半的 BackSpace 與 Escape 是給輸入法的，已經打好的字不能受影響
        xdotool type --delay 150 fu; sleep 0.5; xdotool key --delay 200 BackSpace BackSpace; sleep 1
        xdotool type --delay 150 li; sleep 0.5; xdotool key Escape; settle; open_field "按 Escape" ;;
    chewing)
        want=王小安 alias=Wangxiaoan
        # 聲調與韻母用到數字、分號和空白鍵。字留在組字區，按 Enter 才送出來，那個 Enter 不能送進遊戲
        xdotool type --delay 150 'j;6vul30 '; settle; shot 2-composing
        press Return "送出組字"; open_field "按 Enter 選字"; shot 2-typed
        # 新酷音的 Escape 不清組字區，之後的 Enter 仍然是送字
        xdotool type --delay 150 'xu3'; settle; xdotool key Escape; settle
        press Return "Escape 之後送出組字"; open_field "按 Escape 再按 Enter"; shot 2-escape
        press BackSpace "刪掉最後一個字"; open_field "按 BackSpace" ;;
    table:cangjie5)
        want=王小安 alias=Wangxiaoan
        for code in mg nc jv; do xdotool type --delay 150 "$code"; press space "打出 $code"; done
        open_field "打完三個字" ;;
    mozc-jp) # Enter 送出組字，那個 Enter 不能送進遊戲
        want=さくら alias=Sakura
        xdotool type --delay 150 sakura; settle; shot 2-composing
        press Return "送出組字"; open_field "按 Enter 送出假名" ;;
    hangul) # 最後一個音節留在組字區，按 Enter 才送出來，那個 Enter 不能送進遊戲
        want=김철수 alias=Gimcheolsu
        xdotool type --delay 150 rlacjftn; settle; shot 2-composing
        press Return "送出最後一個音節"; open_field "按 Enter 送出音節" ;;
    esac
    shot 2-composed
    xdotool key Return
    for _ in $(seq 160); do [[ -s "$names" ]] && break; sleep 0.25; done
    grep -qP "^$alias\t$want$" "$names" || fail "對照檔的內容是 $(cat "$names" 2>&1)"
    engine xkb:us::eng # 之後的按鍵不經過拼音
    for _ in $(seq 16); do changes Return 40 || break; done # 其他隊員不改，一路按到標題選單，那裡不理 Enter
    press p "開始遊戲"; settle; maze="$(sum)"
    press e "隊伍資料"; press Return "回到迷宮"; settle; shot 3-roster
    [[ "$(sum)" == "$maze" ]] || fail "按 e、Enter 沒有回到原來的畫面，可能沒走到迷宮"
    [[ "$(dd if="$save" bs=1 skip=129 count=${#alias} 2>/dev/null)" == "$alias" ]] || fail "存檔裡的名字不是 $alias"
    echo "中文名試玩通過：以 $3 打出 $(cut -f2 "$names")，進迷宮，對照檔與存檔正確"
    exit
fi
if [[ "${2:-}" == ui ]]; then
    # 位置照 1280×832 的視窗（docs/spec/019）
    tw=@40,16 cn=@120,16 ja=@192,16 ko=@256,16 original=@328,16 cheat=@400,16 unhurt=@553,386 food=@727,386 points=@640,426 money=@640,466 close=@640,506
    name() { xdotool getwindowname "$win"; }
    first="$(sum)"
    press $cn "切到簡體"; shot 2-simplified
    [[ "$(name)" == *简体中文版 ]] || fail "視窗標題是 $(name)"
    press $ja "切到日文"; shot 2-japanese
    [[ "$(name)" == *日本語版 ]] || fail "視窗標題是 $(name)"
    press $ko "切到韓文"; shot 2-korean
    [[ "$(name)" == *한국어판 ]] || fail "視窗標題是 $(name)"
    press $original "切到英文原版"; shot 2-original
    press $tw "切回繁體"
    [[ "$(sum)" == "$first" && "$(name)" == *繁體中文版 ]] || fail "切回繁體之後畫面不同，或標題是 $(name)"
    press p "開始遊戲"; settle; maze="$(sum)"
    press $cheat "打開作弊"; shot 3-cheats
    press Escape "Esc 關掉視窗"
    [[ "$(sum)" == "$maze" ]] || fail "Esc 送進了遊戲，或視窗沒有關乾淨"
    press $cheat "再打開"
    press $unhurt "不會受傷"; press $food "食物全滿"; press $points "德行與靈力"; press $money "加錢"; shot 4-on
    press $close "關閉"
    press e "隊伍資料"; settle; shot 5-party
    press $cn "在隊伍資料切到簡體"; shot 6-party-simplified
    press Return "離開隊伍資料"
    press Escape "遊戲選單"
    xdotool key s
    for _ in $(seq 120); do [[ "$(at 4)" == 224 ]] && break; sleep 0.25; done # 480 的低位元組
    [[ "$(at 4) $(at 5)" == "224 1" ]] || fail "存檔裡的食物是 $(at 4) $(at 5)"
    [[ "$(od -An -tx1 -j6 -N2 "$save" | tr -d ' ')" == 0911 ]] || fail "存檔裡的錢是 $(od -An -tx1 -j6 -N2 "$save")，109 加 1000 應為 09 11"
    press Return "回到遊戲"
    kill "$game"; wait "$game" 2>/dev/null || true
    launch; sleep 3; title; shot 7-again
    [[ "$(name)" == *简体中文版 ]] || fail "重開之後視窗標題是 $(name)"
    grep -q '"unhurt": true' /out/settings.json && grep -q '"lang": "zh-CN"' /out/settings.json || fail "設定檔是 $(cat /out/settings.json)"
    echo "工具列通過：滑鼠切換四種語言與原版，作弊選項生效並存檔，重開後沿用"
    exit
fi
press F12 "切到原版"; shot 2-english
press F12 "切回中文"
press p "開始遊戲"; sleep 2; shot 3-dungeon
press w "前進"
press Escape "遊戲選單"; shot 4-options
xdotool key s
for _ in $(seq 120); do [[ "$(at 10)" == 11 ]] && break; sleep 0.25; done
[[ "$(at 10)" == 11 ]] || fail "按 s 存檔後位置是 $(at 10)，應為 11"
press Return "回到遊戲"
press e "隊伍資料"; shot 5-party
press Return "離開隊伍資料"
press Escape "遊戲選單"
xdotool key q
for _ in $(seq 120); do kill -0 "$game" 2>/dev/null || break; sleep 0.25; done
if kill -0 "$game" 2>/dev/null; then fail "按 q 之後程式沒有結束"; fi
echo "鍵盤試玩通過：開機、F12 切換、前進、存檔（位置 11）、隊伍資料、離開"
