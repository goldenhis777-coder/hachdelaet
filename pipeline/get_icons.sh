#!/usr/bin/env bash
# Единый набор значков: Microsoft Fluent Emoji 3D (MIT) + плоские флаги из Noto (region-flags).
# Качается в assets/icons/ (не коммитится — большой). Запуск: bash pipeline/get_icons.sh
set -e
D="$(cd "$(dirname "$0")/.." && pwd)/assets/icons"; mkdir -p "$D"; cd "$D"
[ -d fluent ] || { git clone -q --depth 1 --filter=blob:none --sparse https://github.com/microsoft/fluentui-emoji fluent
  (cd fluent && git sparse-checkout set --no-cone '/assets/*/3D/*.png' '/assets/*/Default/3D/*.png' '/assets/*/metadata.json' '/LICENSE'); }
[ -d noto ] || { git clone -q --depth 1 --filter=blob:none --sparse https://github.com/googlefonts/noto-emoji noto
  (cd noto && git sparse-checkout set third_party/region-flags/png); }
echo "icons: $(find fluent/assets -name '*_3d.png' | wc -l) 3D, flags: $(ls noto/third_party/region-flags/png | wc -l)"
