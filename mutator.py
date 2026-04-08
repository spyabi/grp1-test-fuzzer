import random

INTERESTING_VALUES = [0, 1, 127, 128, 255, 0xffff, 0xffffffff]
TOKENS = [b"{", b"}", b"[", b"]", b":", b",", b"127.0.0.1", b"::1"]


def mut_bitflip(data: bytes) -> bytes:
    if not data:
        return data
    res = bytearray(data)
    idx = random.randint(0, len(res) - 1)
    res[idx] ^= (1 << random.randint(0, 7))
    return bytes(res)


def mut_arithmetic(data: bytes) -> bytes:
    if not data:
        return data
    res = bytearray(data)
    idx = random.randint(0, len(res) - 1)
    val = random.randint(-35, 35)
    res[idx] = (res[idx] + val) % 256
    return bytes(res)


def mut_interest(data: bytes) -> bytes:
    if not data:
        return data
    res = bytearray(data)
    idx = random.randint(0, len(res) - 1)
    val = random.choice(INTERESTING_VALUES)
    res[idx] = val % 256
    return bytes(res)


def mut_dictionary(data: bytes) -> bytes:
    if not data:
        return random.choice(TOKENS)
    res = bytearray(data)
    idx = random.randint(0, len(res))
    token = random.choice(TOKENS)
    return bytes(res[:idx] + token + res[idx:])


def mut_delete_chunk(data: bytes) -> bytes:
    if len(data) < 2:
        return data
    res = bytearray(data)
    start = random.randint(0, len(res) - 1)
    end = start + random.randint(1, min(16, len(res) - start))
    del res[start:end]
    return bytes(res)


def mut_splice(data: bytes, other_seed: bytes) -> bytes:
    if not data or not other_seed:
        return data
    idx1 = random.randint(0, len(data))
    idx2 = random.randint(0, len(other_seed))
    return data[:idx1] + other_seed[idx2:]


def mutate(data: bytes, corpus: list[bytes], max_len: int = 256) -> tuple[bytes, str]:
    ops = [
        ("bitflip", lambda x: mut_bitflip(x)),
        ("arithmetic", lambda x: mut_arithmetic(x)),
        ("interest", lambda x: mut_interest(x)),
        ("dictionary", lambda x: mut_dictionary(x)),
        ("delete_chunk", lambda x: mut_delete_chunk(x)),
    ]

    if corpus:
        other = random.choice(corpus)
        ops.append(("splice", lambda x: mut_splice(x, other)))

    op_name, op = random.choice(ops)
    out = op(data)

    if len(out) > max_len:
        out = out[:max_len]

    return out, op_name