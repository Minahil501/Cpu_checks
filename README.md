# CPU Usage Email Monitor

A dependency-free Python script for Linux that samples aggregate CPU usage and
sends an SMTP email only when usage is **strictly greater than 85%**. The cron
installer schedules it every 10 minutes.

## Configure email

On the Linux host, copy `.env.example` to a private config file and edit the
SMTP settings:

```sh
mkdir -p "$HOME/.config"
cp .env.example "$HOME/.config/cpu-monitor.env"
chmod 600 "$HOME/.config/cpu-monitor.env"
nano "$HOME/.config/cpu-monitor.env"
```

Use an SMTP app password or other provider-approved credential. Do not commit
the configured file or put credentials in the crontab.

## Install and test the schedule

Run these commands from the directory containing the project on the Linux host:

```sh
chmod +x install_cron.sh
./install_cron.sh
```

The installer adds or replaces this project's managed crontab entry and
redirects output/errors to `~/cpu-monitor.log`. A successful low-CPU run prints
the usage and sends no email. A high-CPU run sends an email on each scheduled
check while usage remains above threshold. To use a non-default config file:

```sh
./install_cron.sh /absolute/path/to/cpu-monitor.env
```

Run one check manually with:

```sh
python3 monitor_cpu.py
```

The threshold can be overridden with the `CPU_THRESHOLD` environment variable
or `--threshold`. The script reads Linux `/proc/stat`; it must run on the Linux
host being monitored.

## Tests

```sh
python3 -m unittest -v
```
