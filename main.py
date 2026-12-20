"""Fastest run-length encoder.

Reads the single file in /input, strips its line ending, run-length encodes
the lowercase letters (each maximal run becomes letter + decimal length),
and writes the result to /output/<id>.out.

Strategy is chosen from cheap input probes; every branch is correct for any
input, the probes only pick the fastest route:

- one distinct letter: the whole input is a single run;
- few runs of length >= 2 (estimated from a 3072-byte sample): interleave a
  '1' after every letter with a bytearray slice assignment, then let one
  regex substitution collapse the runs of length >= 2;
- at most five distinct letters: regex findall of per-letter runs mapped
  through a precomputed table of short runs;
- otherwise: groupby runs mapped through the same kind of table.
"""

import os
from itertools import groupby
from operator import itemgetter

_SINGLES = tuple(bytes((c,)) for c in range(97, 123))


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    if n == 1:
        return data + b"1"
    letters = [c for c in range(97, 123) if _SINGLES[c - 97] in data]
    if len(letters) == 1:
        return _SINGLES[letters[0] - 97] + str(n).encode()
    if n >= 8192:
        sample = data[:3072]
        long_runs = 0
        for _, group in groupby(sample):
            it = iter(group)
            next(it, None)
            if next(it, None) is not None:
                long_runs += 1
            for _ in it:
                pass
        if long_runs * n // len(sample) < 40000:
            return encode_sparse(data, n)
        if len(letters) <= 5:
            return encode_few_letters(data, letters)
    return encode_general(data, letters)


def encode_sparse(data, n):
    import re

    pieces = [single + str(k).encode()
              for single in _SINGLES for k in range(21)]
    buf = bytearray(b"1" * (2 * n))
    buf[0::2] = data

    def collapse(match):
        run = match.group(0)
        k = len(run) // 2
        if k <= 20:
            return pieces[(run[0] - 97) * 21 + k]
        return run[:1] + str(k).encode()

    return re.sub(rb"(.)1(?:\1(?=1)1)+", collapse, buf)


def encode_few_letters(data, letters):
    import re

    table = {_SINGLES[c - 97] * k: _SINGLES[c - 97] + str(k).encode()
             for c in letters for k in range(1, 21)}
    pattern = re.compile(b"|".join(_SINGLES[c - 97] + b"+" for c in letters))
    runs = pattern.findall(data)
    parts = list(map(table.get, runs))
    fix_long(parts, runs, lambda run: run[:1] + str(len(run)).encode())
    return b"".join(parts)


def encode_general(data, letters):
    text = data.decode()
    table = {chr(c) * k: chr(c) + str(k)
             for c in letters for k in range(1, 21)}
    runs = list(map("".join, map(itemgetter(1), groupby(text))))
    parts = list(map(table.get, runs))
    fix_long(parts, runs, lambda run: run[0] + str(len(run)))
    return "".join(parts).encode()


def fix_long(parts, runs, encode_run):
    # Runs longer than the precomputed table (length > 20) map to None;
    # fill those few slots directly.
    start = 0
    while True:
        try:
            i = parts.index(None, start)
        except ValueError:
            return
        parts[i] = encode_run(runs[i])
        start = i + 1


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        return
    if not names:
        return
    name = names[0]
    with open(os.path.join("/input", name), "rb") as fh:
        data = fh.read()
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    elif data.endswith(b"\r"):
        data = data[:-1]
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", out_name), "wb") as fh:
        fh.write(encode(data))


if __name__ == "__main__":
    main()
