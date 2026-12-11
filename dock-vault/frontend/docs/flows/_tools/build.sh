#!/bin/zsh
# Reconstruye el tablero «Funcionalidades básicas de DocVault».
# Uso:  frontend/docs/flows/_tools/build.sh [--artifact]
#   · edita los datos en _tools/gen_funcionalidades.py (estados ✅🟡⬜⏸) y vuelve a ejecutar.
#   · --artifact genera además review-artefacto.html (versión para publicar como Artefacto de Claude).
# Requiere: python3 (3.10+) y la skill flow-review-canvas en ~/.claude/skills (ver Work/Specs/flow-review-guide.md).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
BOARD="$HERE/../funcionalidades-basicas"
SKILL="$HOME/.claude/skills/flow-review-canvas/scripts/build_canvas.py"
WORK="${FLOWS_WORK:-/tmp/dockvault-flows}"; mkdir -p "$WORK"

python3 "$HERE/gen_funcionalidades.py" "$BOARD/flows.json"
python3 "$SKILL" --model "$BOARD/flows.json" --css "$HERE/dock-vault.css" --out "$WORK/raw.html" --force >/dev/null
python3 "$HERE/postprocess.py" "$WORK/raw.html" "$BOARD/review.html"
if [[ "$1" == "--artifact" ]]; then
  ARTIFACT_TITLE="Flujos de DocVault" python3 "$HERE/postprocess.py" "$WORK/raw.html" "$BOARD/review-artefacto.html" --artifact
fi
