import os
import sys
sys.setrecursionlimit(10000)

# bits: value v (1..N) is bit v-1. POP[m] = popcount, LOW[m] = lowest set bit value,
# HIGH[m] = highest set bit value, for m in 0..255.
POP = [bin(i).count("1") for i in range(256)]
LOW = [0] * 256
HIGH = [0] * 256
for _m in range(1, 256):
    LOW[_m] = (_m & -_m).bit_length()
    HIGH[_m] = _m.bit_length()
# LE[v] = mask of values <= v ; GE[v] = mask of values >= v
LE = [(1 << v) - 1 for v in range(10)]
GE = [0xFF ^ ((1 << (v - 1)) - 1) if v >= 1 else 0xFF for v in range(10)]


_PEERS = {}


def peers_for(n):
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(ps)
        _PEERS[n] = peers
    return peers


_UNITS = {}


def units_for(n):
    units = _UNITS.get(n)
    if units is None:
        units = [[r * n + c for c in range(n)] for r in range(n)]
        units += [[r * n + c for r in range(n)] for c in range(n)]
        _UNITS[n] = units
    return units


def solve_one(n, givens, ineq):
    nn = n * n
    full = (1 << n) - 1
    # peers[i]: row+col neighbours; less[i]: cells that must be > i;
    # greater[i]: cells that must be < i
    peers = peers_for(n)
    less = [[] for _ in range(nn)]
    greater = [[] for _ in range(nn)]
    for a, b in ineq:
        less[a].append(b)
        greater[b].append(a)

    dom0 = [full] * nn
    for i, g in enumerate(givens):
        if g:
            dom0[i] = 1 << (g - 1)

    def propagate(dom, queue):
        # queue: list used as stack of cells whose domain shrank.
        inq = bytearray(nn)
        for i in queue:
            inq[i] = 1
        done_single = bytearray(nn)
        while queue:
            i = queue.pop()
            inq[i] = 0
            d = dom[i]
            if d == 0:
                return False
            if d & (d - 1) == 0:
                if not done_single[i]:
                    done_single[i] = 1
                    nd_bit = ~d
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            if pd == d:
                                return False
                            dom[p] = pd & nd_bit
                            if not inq[p]:
                                inq[p] = 1
                                queue.append(p)
            # i is the smaller side: neighbours in less[i] must exceed min(i)
            if less[i]:
                lo = LOW[d]
                keep = GE[lo + 1] if lo < 9 else 0
                for p in less[i]:
                    pd = dom[p]
                    npd = pd & keep
                    if npd != pd:
                        if npd == 0:
                            return False
                        dom[p] = npd
                        if not inq[p]:
                            inq[p] = 1
                            queue.append(p)
            # i is the larger side: neighbours in greater[i] must be below max(i)
            if not greater[i]:
                continue
            hi = HIGH[d]
            keep = LE[hi - 1]
            for p in greater[i]:
                pd = dom[p]
                npd = pd & keep
                if npd != pd:
                    if npd == 0:
                        return False
                    dom[p] = npd
                    if not inq[p]:
                        inq[p] = 1
                        queue.append(p)
        return True

    degree = [len(less[i]) + len(greater[i]) for i in range(nn)]
    units = units_for(n)

    def hidden_singles(dom):
        # A value that fits in only one cell of a row or column goes there.
        # Returns True if anything was assigned, False if nothing, None on
        # contradiction. Mutates dom (owned by the calling search node).
        assign = {}
        for unit in units:
            counts = [0] * n
            where = [0] * n
            for i in unit:
                d = dom[i]
                while d:
                    bit = d & -d
                    d ^= bit
                    v = bit.bit_length() - 1
                    counts[v] += 1
                    where[v] = i
            for v in range(n):
                if counts[v] == 0:
                    return None
                if counts[v] == 1:
                    i = where[v]
                    bit = 1 << v
                    if dom[i] != bit:
                        if assign.get(i, bit) != bit:
                            return None
                        assign[i] = bit
        if not assign:
            return False
        for i, bit in assign.items():
            dom[i] = bit
        if not propagate(dom, list(assign)):
            return None
        return True

    def search(dom):
        while True:
            # pick undecided cell with fewest candidates (MRV), ties broken
            # toward the cell tied into more inequalities
            best = -1
            best_pop = 99
            best_deg = -1
            for i in range(nn):
                d = dom[i]
                if d & (d - 1):
                    pc = POP[d]
                    if pc < best_pop or (pc == best_pop and degree[i] > best_deg):
                        best_pop = pc
                        best_deg = degree[i]
                        best = i
            if best < 0:
                return dom
            if best_pop >= 3:
                hs = hidden_singles(dom)
                if hs is None:
                    return None
                if hs:
                    continue
            break
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            nd = dom[:]
            nd[best] = bit
            if propagate(nd, [best]):
                r = search(nd)
                if r is not None:
                    return r
        return None

    dom = dom0[:]
    # only givens and inequality endpoints can shrink anything at first
    seed = [i for i, g in enumerate(givens) if g]
    for a, b in ineq:
        seed.append(a)
        seed.append(b)
    if not propagate(dom, seed):
        return None
    sol = search(dom)
    return [LOW[d] for d in sol]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        ineq = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineq.append((r1 * n + c1, r2 * n + c2))
        sol = solve_one(n, givens, ineq)
        for r in range(n):
            out_lines.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as f:
        f.write("\n".join(out_lines) + "\n")


if __name__ == "__main__":
    main()
