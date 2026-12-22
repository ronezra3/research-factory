from secrets import token_hex

from protocol import encode


def submit(vault, package):
    return vault.put(token_hex(32), encode(package))
