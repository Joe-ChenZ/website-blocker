import os
import tempfile
import time
from datetime import datetime, timedelta

import chessguard
from chessguard import render_block, replace_section

original = open("hosts.test").read()
block = render_block(["chess.com", "www.chess.com"])

once = replace_section(original, block)
twice = replace_section(once, block)

assert once == twice                           # running again changes nothing
assert replace_section(once, "") == original   # empty block restores the original

# unlock and lock, using temporary files instead of the real ones
with tempfile.TemporaryDirectory() as tmp:
    chessguard.HOSTS_PATH = os.path.join(tmp, "hosts")
    chessguard.UNLOCK_PATH = os.path.join(tmp, "unlock")
    with open(chessguard.HOSTS_PATH, "w") as f:
        f.write("127.0.0.1 localhost\n")

    def is_blocked():
        with open(chessguard.HOSTS_PATH) as f:
            return "0.0.0.0 chess.com" in f.read()

    # a daily window that is closed now
    now = datetime.now()
    window = ((now + timedelta(hours=2)).time(), (now + timedelta(hours=3)).time())
    chessguard.load_config = lambda: (["chess.com"], *window)

    chessguard.main([])
    assert is_blocked()

    chessguard.main(["unlock", "30"])
    assert not is_blocked()
    assert abs(chessguard.unlocked_until() - time.time() - 30 * 60) < 5
    chessguard.main([])                        # the timer must not undo the unlock
    assert not is_blocked()

    chessguard.main(["lock"])
    assert is_blocked()

    for stale in (str(int(time.time()) - 1), "garbage"):
        with open(chessguard.UNLOCK_PATH, "w") as f:
            f.write(stale)
        chessguard.main([])                    # expired or unreadable means blocked
        assert is_blocked()

print(once)
print("all checks passed")
