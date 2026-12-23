#!/usr/bin/env python3
"""Zero-dependency independent verifier for an extremal girth >= 5 witness."""
import collections, hashlib, json, pathlib, sys

def decode_graph6(line: str):
    data = [ord(c) - 63 for c in line.strip()]
    if not data:
        raise ValueError("Empty graph6 string")
    idx = 0
    if data[0] < 63:
        n = data[0]; idx = 1
    elif data[0] == 63 and len(data) >= 4 and data[1] < 63:
        n = (data[1] << 12) | (data[2] << 6) | data[3]; idx = 4
    else:
        raise ValueError("Unsupported graph6 header")
    bits = []
    for b in data[idx:]:
        for s in (5, 4, 3, 2, 1, 0):
            bits.append((b >> s) & 1)
    edges = []
    k = 0
    for j in range(1, n):
        for i in range(j):
            if bits[k]:
                edges.append((i, j))
            k += 1
    return n, edges

def verify(n: int, edges):
    adj = [0] * n
    seen = set()
    for u, v in edges:
        assert isinstance(u, int) and isinstance(v, int), "Non-integer vertex"
        assert 0 <= u < n and 0 <= v < n and u != v, f"Invalid edge ({u}, {v})"
        e = (u, v) if u < v else (v, u)
        assert e not in seen, f"Duplicate edge {e}"
        seen.add(e)
        adj[u] |= 1 << v
        adj[v] |= 1 << u

    c3 = 0
    c4 = 0
    for u in range(n):
        au = adj[u]
        for v in range(u + 1, n):
            cn = (au & adj[v]).bit_count()
            if (au >> v) & 1:
                if cn > 0:
                    c3 += cn
            elif cn >= 2:
                c4 += cn * (cn - 1) // 2

    assert c3 == 0, f"Found triangles (C3): {c3}"
    assert c4 == 0, f"Found 4-cycles (C4): {c4}"

    # Verify exact girth = 5 via BFS shortest cycle & connectedness/diameter
    shortest_cycle = 10**9
    diameter = 0
    for s in range(n):
        dist = [-1] * n
        parent = [-1] * n
        dist[s] = 0
        q = collections.deque([s])
        visited = 0
        while q:
            u = q.popleft()
            visited += 1
            if dist[u] > diameter:
                diameter = dist[u]
            mask = adj[u]
            while mask:
                lsb = mask & -mask
                w = lsb.bit_length() - 1
                mask ^= lsb
                if dist[w] == -1:
                    dist[w] = dist[u] + 1
                    parent[w] = u
                    q.append(w)
                elif parent[u] != w:
                    cyc = dist[u] + dist[w] + 1
                    if cyc < shortest_cycle:
                        shortest_cycle = cyc
        assert visited == n, "Graph is disconnected"

    degs = sorted(adj[u].bit_count() for u in range(n))
    deg_hist = dict(sorted(collections.Counter(degs).items()))
    return len(seen), shortest_cycle, diameter, deg_hist

def main():
    here = pathlib.Path(__file__).resolve().parent
    g6_files = list(here.glob("*.g6"))
    assert len(g6_files) == 1, f"Expected one .g6 file, found {g6_files}"
    g6_path = g6_files[0]
    g6_bytes = g6_path.read_bytes()
    n, g6_edges = decode_graph6(g6_bytes.decode("ascii"))
    m, girth, diam, hist = verify(n, g6_edges)

    meta = json.loads((here / "edges.json").read_text(encoding="utf-8"))
    json_edges = {tuple(sorted(e)) for e in meta["edges"]}
    assert meta["n"] == n and set(g6_edges) == json_edges, "edges.json and .g6 mismatch!"

    print(f"VERIFIED OK: {g6_path.name}")
    print(f"  |V|       = {n}")
    print(f"  |E|       = {m}")
    print(f"  girth     = {girth} (C3 = 0, C4 = 0)")
    print(f"  diameter  = {diam} (connected)")
    print(f"  deg_hist  = {hist}")
    print(f"  sha256    = {hashlib.sha256(g6_bytes).hexdigest()}")

if __name__ == "__main__":
    main()
