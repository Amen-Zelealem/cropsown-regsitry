#!/usr/bin/env bash
# Retry a staff UI build only when next/font reports a transient download error.
set -u

if [[ $# -eq 0 ]]; then
    echo "Usage: bash $0 <build command> [args...]" >&2
    exit 2
fi

delay=${STAFF_UI_BUILD_RETRY_DELAY_SECONDS:-20}
attempt=1
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
app_dir=${STAFF_UI_APP_DIR:-"$script_dir/../.app"}

while :; do
    log_file=$(mktemp)
    "$@" 2>&1 | tee "$log_file"
    build_status=${PIPESTATUS[0]}

    if [[ $build_status -eq 0 ]]; then
        rm -f "$log_file"
        exit 0
    fi

    if [[ $attempt -ge 3 ]] || ! grep -Fq 'next/font' "$log_file"; then
        rm -f "$log_file"
        exit "$build_status"
    fi

    rm -f "$log_file"
    # Next rebuilds clear .next at startup, but remove any partial output now so
    # the following attempt cannot consume artifacts from a failed build.
    rm -rf "$app_dir/.next"
    sleep "$delay"
    attempt=$((attempt + 1))
done
