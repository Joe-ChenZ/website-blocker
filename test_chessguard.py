from chessguard import render_block, replace_section

original = open("hosts.test").read()
block = render_block(["chess.com", "www.chess.com"])

once = replace_section(original, block)
twice = replace_section(once, block)

assert once == twice                           # running again changes nothing
assert replace_section(once, "") == original   # empty block restores the original

print(once)
print("all checks passed")