# CPU Monitor Demo (Ubuntu / WSL)

Run these commands in the Ubuntu/WSL terminal. The monitor reads Linux
`/proc/stat`, so run it in WSL/Linux, not PowerShell.

## 1. Go to the project and run the tests

```sh
cd "/mnt/d/UCP/SEMESTER 8/DevOps/cron_job/Cpu_checks"
python3 -m unittest -v
```

The tests cover the important boundary: no email at 85% or below, and an
email above 85%.

## 2. Configure email privately (one-time setup)

```sh
mkdir -p "$HOME/.config"
if [ ! -f "$HOME/.config/cpu-monitor.env" ]; then
    cp .env.example "$HOME/.config/cpu-monitor.env"
fi
nano "$HOME/.config/cpu-monitor.env"
chmod 600 "$HOME/.config/cpu-monitor.env"
```

Fill in the SMTP values in the private file. For Gmail, use
`smtp.gmail.com`, port `587`, TLS `true`, your full Gmail address for both
`SMTP_USERNAME` and `SMTP_FROM`, and a provider-approved app password for
`SMTP_PASSWORD`. Keep the password out of the demo, GitHub, and the crontab.

## 3. Start cron and install the 10-minute schedule

In WSL, start the cron service:

```sh
sudo service cron start
```

Install the project's cron entry and confirm it is listed:

```sh
chmod +x install_cron.sh
./install_cron.sh
crontab -l
```

The listing should include `*/10 * * * *`, meaning once every ten minutes.
Cron only runs while this WSL environment is running.

## 4. Demonstrate the alert and log

Run a normal check. It uses the real 85% threshold:

```sh
python3 monitor_cpu.py
```

If usage is 85% or lower, it prints the measurement and sends no email. The
unit tests in step 1 demonstrate the strict threshold boundary without
artificially loading the machine.

To demonstrate SMTP delivery without stressing the machine, you can make a
one-time manual run with a lower threshold:

```sh
python3 monitor_cpu.py --threshold 0
```

This may send a test email if measured CPU usage is above 0%. It changes only
that manual run; the cron job continues to use 85%.

Cron redirects its own output to `~/cpu-monitor.log`. The file does not exist
until cron has run at least once, so it is normal for `tail` to report
"No such file or directory" right after installation. Check the service and
schedule, then wait for the next ten-minute run:

```sh
sudo service cron status
crontab -l
tail -n 20 "$HOME/cpu-monitor.log"
```

To watch the log after it has been created:

```sh
tail -f "$HOME/cpu-monitor.log"
```

Press `Ctrl+C` to stop watching.
