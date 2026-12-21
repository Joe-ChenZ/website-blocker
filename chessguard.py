#!/usr/bin/env python3
"""chessguard: block chess sites in /etc/hosts outside an allowed time window."""
import configparser
import os
import tempfile
from datetime import datetime

HOSTS_PATH = "/etc/hosts"
CONF_PATH = "/etc/chessguard.conf"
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


def main():
    domains, start, end = load_config()
    blocked = not in_allowed_window(datetime.now().time(), start, end)
    block = render_block(domains) if blocked else ""

    with open(HOSTS_PATH) as f:
        current = f.read()

    updated = replace_section(current, block)
    if updated != current:  # only touch the file when something changed
        write_atomically(HOSTS_PATH, updated)


if __name__ == "__main__":
    main()