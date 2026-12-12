#!/usr/bin/env bash
# BTS-PQ-1 Task 0.5 / R18: Formal model cross-check script.
#
# Runs the Python BFS model and the TLA+ TLC model checker over every
# configuration in configs/ and requires their distinct-state counts to
# match. Fails closed when either tool is missing (AX-R18, FV-01, FV-02).
#
# Environment:
#   JAVA_BIN       path to a java executable (default: java on PATH)
#   TLC_JAR        path to tla2tools.jar
#   TLA2TOOLS_JAR  fallback name for TLC_JAR
#
# Usage: ./run.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TLA_FILE="${SCRIPT_DIR}/PQAuthority.tla"
CONFIG_DIR="${SCRIPT_DIR}/configs"
MODEL="${SCRIPT_DIR}/model.py"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

# --- Locate Java ------------------------------------------------------------
JAVA=""
if [[ -n "${JAVA_BIN:-}" ]]; then
  [[ -x "${JAVA_BIN}" ]] || die "JAVA_BIN is set but not executable: ${JAVA_BIN}"
  JAVA="${JAVA_BIN}"
elif command -v java >/dev/null 2>&1; then
  JAVA="$(command -v java)"
fi

# --- Locate TLC -------------------------------------------------------------
TLC_CMD=()
if [[ -n "${TLC_JAR:-}" || -n "${TLA2TOOLS_JAR:-}" ]]; then
  JAR="${TLC_JAR:-${TLA2TOOLS_JAR}}"
  [[ -f "${JAR}" ]] || die "TLC jar not found: ${JAR}"
  [[ -n "${JAVA}" ]] || die "A Java runtime is required to run the TLC jar."
  TLC_CMD=("${JAVA}" -cp "${JAR}" tlc2.TLC)
elif [[ -f "${SCRIPT_DIR}/vendor/tla2tools.jar" ]]; then
  [[ -n "${JAVA}" ]] || die "A Java runtime is required to run the TLC jar."
  TLC_CMD=("${JAVA}" -cp "${SCRIPT_DIR}/vendor/tla2tools.jar" tlc2.TLC)
elif [[ -f /usr/share/java/tla2tools.jar ]]; then
  [[ -n "${JAVA}" ]] || die "A Java runtime is required to run the TLC jar."
  TLC_CMD=("${JAVA}" -cp /usr/share/java/tla2tools.jar tlc2.TLC)
elif command -v tlc >/dev/null 2>&1; then
  TLC_CMD=("$(command -v tlc)")
else
  cat >&2 <<'EOF'
ERROR: TLC (the TLA+ model checker) is not installed.
AX-R18 requires the Python BFS and TLC cross-check to run.

Install a JDK and the pinned TLC jar:
  sudo apt-get install -y default-jre
  mkdir -p formal/pq_authority/vendor
  curl -fsSL -o formal/pq_authority/vendor/tla2tools.jar \
    https://github.com/tlaplus/tlaplus/releases/download/v1.8.0/tla2tools.jar

Or set JAVA_BIN and TLC_JAR to existing paths.
EOF
  exit 1
fi

[[ -f "${TLA_FILE}" ]] || die "Missing TLA+ spec: ${TLA_FILE}"
[[ -f "${MODEL}" ]] || die "Missing Python model: ${MODEL}"
[[ -d "${CONFIG_DIR}" ]] || die "Missing config directory: ${CONFIG_DIR}"

echo "=== BTS-PQ-1 Formal Model Cross-Check ==="
echo ""

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

checked=0

for config in "${CONFIG_DIR}"/*.json; do
  [[ -e "${config}" ]] || die "No configuration files in ${CONFIG_DIR}"
  name="$(basename "${config}" .json)"
  cfg_file="${TMP_DIR}/${name}.cfg"
  meta_dir="${TMP_DIR}/meta-${name}"
  mkdir -p "${meta_dir}"

  # The Python model also writes the TLC configuration file. It exits
  # non-zero when the configuration does not match its declared class,
  # count, or quantum-safety flag.
  if ! py_json="$(python3 "${MODEL}" --config "${config}" --emit-tla-cfg "${cfg_file}")"; then
    echo "${py_json:-}"
    die "Python model rejected configuration ${name}"
  fi

  py_states="$(printf '%s' "${py_json}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["states"])')"
  py_class="$(printf '%s' "${py_json}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["class"])')"
  py_safe="$(printf '%s' "${py_json}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["quantum_safe"])')"

  if ! tlc_out="$("${TLC_CMD[@]}" -deadlock -cleanup -workers 1 \
        -metadir "${meta_dir}" -config "${cfg_file}" "${TLA_FILE}" 2>&1)"; then
    printf '%s\n' "${tlc_out}" | tail -30
    die "TLC exited non-zero for configuration ${name}"
  fi
  if printf '%s\n' "${tlc_out}" | grep -q '^Error:'; then
    printf '%s\n' "${tlc_out}" | tail -30
    die "TLC reported an error for configuration ${name}"
  fi

  tlc_states="$(printf '%s\n' "${tlc_out}" \
    | grep -oE '[0-9]+ distinct states found' \
    | grep -oE '^[0-9]+' \
    | head -n1 || true)"
  [[ -n "${tlc_states}" ]] || die "Could not read a distinct-state count from TLC for ${name}"

  if [[ "${py_states}" != "${tlc_states}" ]]; then
    echo "  python=${py_states} tlc=${tlc_states} class=${py_class} safe=${py_safe}"
    die "State-count mismatch for configuration ${name}"
  fi

  printf '  %-30s python=%-4s tlc=%-4s class=%s safe=%s\n' \
    "${name}" "${py_states}" "${tlc_states}" "${py_class}" "${py_safe}"
  checked=$((checked + 1))
done

[[ "${checked}" -gt 0 ]] || die "No configurations were checked"

echo ""
echo "Python and TLC state counts match for all configs"
echo "(${checked} configurations checked)"
