#!/usr/bin/env python3
"""chessguard: block chess sites in /etc/hosts outside an allowed time window."""
import argparse
import configparser
import os
import sys
import tempfile
import time
from datetime import datetime

HOSTS_PATH = "/etc/hosts"
CONF_PATH = "/etc/chessguard.conf"
UNLOCK_PATH = "/run/chessguard.unlock"  # /run is cleared on reboot, which re-locks
MAX_UNLOCK_MINUTES = 24 * 60
BEGIN = "# BEGIN chessguard"
END = "# END chessguard"


def render_block(domains):
    """Return the marked block of hosts lines for these domains.

    TODO (you):
    - one IPv4 line (0.0.0.0) and one IPv6 line (::) per domain
    - wrap the lines in BEGIN and END markers
    - return "" if domains is empty
    """
    if not domains:
        return ""
    
    new_domains = ["\n" + BEGIN]

    for domain in domains:
        new_domains.append(f"0.0.0.0 {domain}")
        new_domains.append(f":: {domain}")

    new_domains.append(END)
    return "\n".join(new_domains)


def replace_section(text, block):
    """Return `text` with the chessguard section replaced by `block`.

    TODO (you), think about these cases:
    - section doesn't exist yet: append the block
    - section exists: replace everything between the markers, markers included
    - block is "": the section should be removed entirely
    - running it twice in a row must give identical output
    - missing trailing newline at the end of the file
    """
    # if it doesn't have chess block, append the block
    if BEGIN not in text:
        text += block
    else:
    # if it has chess block, replace the block
        start = text.find("\n" + BEGIN)
        end = text.find(END) + len(END)
        text = text[:start] + block + text[end:]

    return text


def load_config(path=CONF_PATH):
    cfg = configparser.ConfigParser()
    cfg.read(path)
    section = cfg["chessguard"]
    domains = [d.strip() for d in section["domains"].split(",") if d.strip()]
    start = datetime.strptime(section["allowed_start"], "%H:%M").time()
    end = datetime.strptime(section["allowed_end"], "%H:%M").time()
    return domains, start, end


def in_allowed_window(now, start, end):
    """True if `now` is inside [start, end). Also handles windows crossing midnight."""
    if start <= end:
        return start <= now < end
    return now >= start or now < end


def write_atomically(path, content):
    """Write to a temp file in the same folder, then rename over the target."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w") as f:
            f.write(content)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def unlocked_until():
    """Return the timestamp the current unlock ends at, or 0 if there is none."""
    try:
        with open(UNLOCK_PATH) as f:
            return int(f.read())
    except (FileNotFoundError, ValueError):
        return 0


def unlock(minutes):
    """Allow the sites for `minutes` from now. Replaces any earlier unlock."""
    until = int(time.time()) + minutes * 60
    write_atomically(UNLOCK_PATH, str(until))
    return until


def lock():
    """End an unlock early."""
    if os.path.exists(UNLOCK_PATH):
        os.unlink(UNLOCK_PATH)


def apply():
    """Update the hosts file to match the current time. Returns True if blocked."""
    domains, start, end = load_config()
    allowed = (
        in_allowed_window(datetime.now().time(), start, end)
        or time.time() < unlocked_until()
    )
    block = "" if allowed else render_block(domains)

    with open(HOSTS_PATH) as f:
        current = f.read()

    updated = replace_section(current, block)
    if updated != current:  # only touch the file when something changed
        write_atomically(HOSTS_PATH, updated)
    return not allowed


def minutes_arg(value):
    minutes = int(value)
    if not 1 <= minutes <= MAX_UNLOCK_MINUTES:
        raise argparse.ArgumentTypeError(f"must be between 1 and {MAX_UNLOCK_MINUTES}")
    return minutes


def main(argv=None):
    parser = argparse.ArgumentParser(description="Block sites outside an allowed time window.")
    commands = parser.add_subparsers(dest="command")
    unlock_parser = commands.add_parser("unlock", help="allow the sites for some minutes")
    unlock_parser.add_argument("minutes", type=minutes_arg)
    commands.add_parser("lock", help="end an unlock early")
    args = parser.parse_args(argv)

    # with no command (how the timer runs it), just apply the rules
    try:
        if args.command == "unlock":
            until = unlock(args.minutes)
            apply()
            print(f"Unlocked until {datetime.fromtimestamp(until):%a %H:%M}.")
        elif args.command == "lock":
            lock()
            print("Locked." if apply() else "Unlock ended, but the daily window is open now.")
        else:
            apply()
    except PermissionError:
        sys.exit("chessguard: permission denied, run it with sudo")


if __name__ == "__main__":
    main()
