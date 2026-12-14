"""Validate the 600 simulated INA3221 CH3 samples. Python 3, standard library only."""
import csv
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "ch3-simulation.csv"
DIGEST = "dca700550f0b13640dc0b09f72e2dd4126e77ca98956088b8795d155e51c73e1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    require(sha256(DATA.read_bytes()).hexdigest() == DIGEST, "CSV checksum mismatch")
    with DATA.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))[1:]
    require(len(rows) == 600, "Expected three runs of 200 samples")
    n = Counter()
    total = Counter()
    peak = (-1, "")
    for i, row in enumerate(rows):
        seq, run, sec, phase, shunt, bus, mv, uv, ma, mw, tick = row
        shunt, bus, mv, uv, ma, mw, tick = map(int, (shunt, bus, mv, uv, ma, mw, tick))
        expected = next(name for end, name in [
            (30, "待机"), (50, "启动"), (90, "空载"), (150, "带载"),
            (180, "卸载"), (200, "停机")
        ] if i % 200 < end)
        require((int(seq), int(run), Decimal(sec) * 10, phase, tick) ==
                (i + 1, i // 200 + 1, i, expected, 100 * i + 5), f"Sequence at {i + 1}")
        # Register field starts at bit 3. This data contains nonnegative samples.
        require(0 <= shunt <= 32767 and 0 <= bus <= 65535, f"Register at {i + 1}")
        raw_uv = (shunt >> 3) * 40
        raw_mv = (bus >> 3) * 8
        raw_ma = raw_uv // 10  # 10 milliohms
        require((uv, mv, ma, mw) == (raw_uv, raw_mv, raw_ma, raw_mv * raw_ma // 1000),
                f"Conversion at {i + 1}")
        peak = max(peak, (mw, sec))
        n[phase] += 1
        total[phase] += mw
    for phase, count in n.items():
        print(f"{phase}: {count:3d} samples  {total[phase]/count/1000:.3f} W  {total[phase]/10000:.4f} J")
    print(f"600/600 OK | peak {peak[0]/1000:.3f} W at {peak[1]} s | total {sum(total.values())/10000:.4f} J")


if __name__ == "__main__":
    main()
