# chessguard

Blocks distracting sites (chess.com, lichess.org, YouTube) on Linux, except during a daily time window.

A systemd timer runs `chessguard.py` about once a minute. Outside the allowed window, the script adds a marked section to `/etc/hosts` that points each domain at `0.0.0.0` and `::`. Inside the window, it removes that section. The rest of the file is left alone.

## Requirements

- Linux with systemd
- Python 3 (standard library only)
- sudo access

## Install

Run this from the repo folder:

```bash
bash migration_script.sh
```

It copies these files, then enables and starts the timer:

| File | Installed to |
| --- | --- |
| `chessguard.py` | `/usr/local/bin/chessguard.py` |
| `chessguard.conf` | `/etc/chessguard.conf` |
| `chessguard.service` | `/etc/systemd/system/chessguard.service` |
| `chessguard.timer` | `/etc/systemd/system/chessguard.timer` |

## Configure

Edit `chessguard.conf`, then run `bash migration_script.sh` again. The change applies on the next run.

```ini
[chessguard]
domains = chess.com, www.chess.com, youtube.com, www.youtube.com
allowed_start = 18:00
allowed_end = 19:00
```

- **`domains`**: comma-separated. `/etc/hosts` has no wildcards, so list every subdomain you want blocked (`www.`, `m.` and so on).
- **`allowed_start`, `allowed_end`**: 24-hour local time. The sites are open from the start time up to, but not including, the end time. The window can cross midnight, for example `22:00` to `01:00`.

If you change the `.service` or `.timer` file, also run this after installing:

```bash
sudo systemctl daemon-reload
sudo systemctl restart chessguard.timer
```

## Unlock for a while

Allow the sites for a number of minutes, here 30:

```bash
sudo chessguard.py unlock 30
```

They're blocked again on the first timer run after the time is up, usually within a minute or two. To block them sooner:

```bash
sudo chessguard.py lock
```

- Running `unlock` again starts over from now, it doesn't add to the time left.
- The most you can unlock at once is 1440 minutes (24 hours).
- A reboot ends the unlock.
- `lock` doesn't override the daily window.

## Check that it works

```bash
systemctl list-timers chessguard.timer      # should show a next run
journalctl -u chessguard.service -n 10      # recent runs
getent ahosts youtube.com                   # 0.0.0.0 and :: when blocked
```

To apply the rules right away, run `sudo systemctl start chessguard.service`.

## Troubleshooting

**The timer isn't listed.** It isn't running. Start it with `sudo systemctl enable --now chessguard.timer`.

**A site still opens in Chrome.** First check that `getent` shows it as blocked. If it does, the cause is in the browser:

- Chrome may be reusing old connections. Restart it fully with `chrome://restart`; closing the tabs isn't enough.
- Secure DNS can bypass `/etc/hosts`. Turn it off in `chrome://settings/security`.
- The site may be loading from files stored in your Chrome profile. YouTube, for example, installs a service worker that can do this.

If it still opens, you can block it with a Chrome policy:

```bash
sudo mkdir -p /etc/opt/chrome/policies/managed
echo '{"URLBlocklist": ["youtube.com", "chess.com", "lichess.org"]}' | sudo tee /etc/opt/chrome/policies/managed/chessguard.json
```

Then open `chrome://policy` and click **Reload policies**. chessguard doesn't manage this file, so the policy blocks the sites all day, including during the allowed window. Delete the file to undo it.

## Test

```bash
python3 test_chessguard.py
```

The test uses the sample file `hosts.test` and doesn't touch `/etc/hosts`.

## Uninstall

```bash
sudo systemctl disable --now chessguard.timer
sudo sed -i '/^# BEGIN chessguard$/,/^# END chessguard/d' /etc/hosts
sudo rm /etc/systemd/system/chessguard.{service,timer} /usr/local/bin/chessguard.py /etc/chessguard.conf
sudo systemctl daemon-reload
```

If you added the Chrome policy, remove that too:

```bash
sudo rm /etc/opt/chrome/policies/managed/chessguard.json
```
