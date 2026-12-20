#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
config_file="${1:-$HOME/.config/cpu-monitor.env}"
log_file="${CPU_MONITOR_LOG_FILE:-$HOME/cpu-monitor.log}"
python_bin="${PYTHON_BIN:-$(command -v python3 || true)}"

if [[ -z "$python_bin" ]]; then
    echo "python3 is required but was not found in PATH." >&2
    exit 1
fi
if ! command -v crontab >/dev/null 2>&1; then
    echo "crontab is required; install cron on this Linux host first." >&2
    exit 1
fi
if [[ ! -f "$config_file" ]]; then
    echo "Email configuration not found: $config_file" >&2
    echo "Copy .env.example to that path and fill in your SMTP settings first." >&2
    exit 1
fi

chmod 600 "$config_file"

shell_quote() {
    printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

cron_entry="*/10 * * * * $(shell_quote "$python_bin") $(shell_quote "$script_dir/monitor_cpu.py") --config $(shell_quote "$config_file") >> $(shell_quote "$log_file") 2>&1 # cpu-monitor-managed"
existing="$(crontab -l 2>/dev/null || true)"
remaining="$(printf '%s\n' "$existing" | grep -vF '# cpu-monitor-managed' || true)"

{
    if [[ -n "$remaining" ]]; then
        printf '%s\n' "$remaining"
    fi
    printf '%s\n' "$cron_entry"
} | crontab -

echo "CPU monitoring cron job installed (every 10 minutes)."
echo "Output and errors are logged to: $log_file"
