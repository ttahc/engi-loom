#!/bin/sh
# Official upstream release and exact native commit only; no upstream code execution.
set -eu
out="$1"
mkdir "$out"
curl -fL --retry 2 --max-time 120 -o "$out/upstream.FCStd" https://raw.githubusercontent.com/Nicolai-Electronics/tanmatsu-mechanical/09a81249c02787f4dc9183d4df942b4111e8dded/tanmatsu.FCStd
for part in speaker_adapter spacer; do
  curl -fL --retry 2 --max-time 120 -o "$out/$part.step" "https://github.com/Nicolai-Electronics/tanmatsu-mechanical/releases/download/release-6/$part.step"
done
(cd "$out"; sha256sum -c <<'SUM'
0adaae78834c6298c1e16d8a454e0749c167caf44557b1ddd3e03527712b34df  upstream.FCStd
aabf1f20568a6b4aa2fa840f0dc5417279a0e0b1e87eed3a9284cf2ffc456ceb  speaker_adapter.step
a6577c1ab12c8f373eb3ed857f0acd58236d84578e91fa3042abc73bba966f3f  spacer.step
SUM
)
