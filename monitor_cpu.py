#!/usr/bin/env python3
"""Check Linux CPU utilization and send an email when it exceeds a threshold."""

import argparse
import os
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage
from pathlib import Path


DEFAULT_THRESHOLD = 85.0
SAMPLE_INTERVAL_SECONDS = 1.0
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "cpu-monitor.env"


class EmailConfig:
    def __init__(self, host, port, username, password, sender, recipient, use_tls):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender
        self.recipient = recipient
        self.use_tls = use_tls

    @classmethod
    def from_environment(cls, values):
        required = (
            "SMTP_HOST",
            "SMTP_PORT",
            "SMTP_USERNAME",
            "SMTP_PASSWORD",
            "SMTP_FROM",
            "ALERT_EMAIL_TO",
        )
        missing = [key for key in required if not values.get(key)]
        if missing:
            raise ValueError("Missing email settings: " + ", ".join(missing))

        try:
            port = int(values["SMTP_PORT"])
        except ValueError as exc:
            raise ValueError("SMTP_PORT must be an integer") from exc
        if not 1 <= port <= 65535:
            raise ValueError("SMTP_PORT must be between 1 and 65535")

        tls_value = values.get("SMTP_USE_TLS", "true").strip().lower()
        if tls_value not in ("true", "false"):
            raise ValueError("SMTP_USE_TLS must be 'true' or 'false'")

        return cls(
            host=values["SMTP_HOST"],
            port=port,
            username=values["SMTP_USERNAME"],
            password=values["SMTP_PASSWORD"],
            sender=values["SMTP_FROM"],
            recipient=values["ALERT_EMAIL_TO"],
            use_tls=tls_value == "true",
        )


def read_cpu_times(stat_path="/proc/stat"):
    with open(stat_path, "r", encoding="ascii") as stat_file:
        first_line = stat_file.readline().split()

    if not first_line or first_line[0] != "cpu" or len(first_line) < 6:
        raise ValueError("Could not read aggregate CPU counters from " + stat_path)

    counters = [int(value) for value in first_line[1:9]]
    idle = counters[3] + counters[4]
    return sum(counters), idle


def measure_cpu_usage(
    stat_path="/proc/stat",
    sleep_fn=time.sleep,
    interval=SAMPLE_INTERVAL_SECONDS,
):
    total_before, idle_before = read_cpu_times(stat_path)
    sleep_fn(interval)
    total_after, idle_after = read_cpu_times(stat_path)

    total_delta = total_after - total_before
    idle_delta = idle_after - idle_before
    if total_delta <= 0 or idle_delta < 0:
        raise ValueError("CPU counters did not advance as expected")

    return max(0.0, min(100.0, 100.0 * (total_delta - idle_delta) / total_delta))


def load_environment_file(path, required):
    values = {}
    config_path = Path(path).expanduser()
    try:
        lines = config_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        if required:
            raise ValueError("Email configuration file not found: " + str(config_path))
        lines = []

    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise ValueError(
                "Invalid setting in {} at line {}".format(config_path, line_number)
            )
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if not key:
            raise ValueError(
                "Invalid setting in {} at line {}".format(config_path, line_number)
            )
        values[key] = value

    values.update(os.environ)
    return values


def should_send_alert(cpu_percent, threshold=DEFAULT_THRESHOLD):
    return cpu_percent > threshold


def send_alert(cpu_percent, config, threshold=DEFAULT_THRESHOLD):
    message = EmailMessage()
    message["Subject"] = "CPU usage alert: {:.2f}%".format(cpu_percent)
    message["From"] = config.sender
    message["To"] = config.recipient
    message.set_content(
        "CPU usage is {:.2f}%, above the configured {:.2f}% threshold.".format(
            cpu_percent, threshold
        )
    )

    if config.use_tls and config.port == 465:
        with smtplib.SMTP_SSL(
            config.host, config.port, context=ssl.create_default_context()
        ) as server:
            server.login(config.username, config.password)
            server.send_message(message)
        return

    with smtplib.SMTP(config.host, config.port) as server:
        if config.use_tls:
            server.starttls(context=ssl.create_default_context())
        server.login(config.username, config.password)
        server.send_message(message)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--threshold",
        type=float,
        default=os.environ.get("CPU_THRESHOLD", DEFAULT_THRESHOLD),
        help="Send an alert only when CPU usage is strictly above this percent.",
    )
    parser.add_argument(
        "--config",
        help="Path to the SMTP environment file (defaults to ~/.config/cpu-monitor.env).",
    )
    args = parser.parse_args(argv)
    if not 0 <= args.threshold <= 100:
        parser.error("--threshold must be between 0 and 100")

    try:
        cpu_percent = measure_cpu_usage()
        print("CPU usage: {:.2f}%".format(cpu_percent))
        if not should_send_alert(cpu_percent, args.threshold):
            return 0

        config_path = (
            args.config
            or os.environ.get("CPU_MONITOR_ENV_FILE")
            or str(DEFAULT_CONFIG_PATH)
        )
        config_is_explicit = bool(args.config or os.environ.get("CPU_MONITOR_ENV_FILE"))
        values = load_environment_file(config_path, required=config_is_explicit)
        config = EmailConfig.from_environment(values)
        send_alert(cpu_percent, config, args.threshold)
        print("Alert email sent to " + config.recipient)
        return 0
    except (OSError, ValueError, smtplib.SMTPException) as exc:
        print("CPU monitor error: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
