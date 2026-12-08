import os
from heapq import heappop, heappush

STRIDE = 11
BITS = [1 << i for i in range(256)]
DIRS = (-11, 11, -1, 1)
KIND = bytearray(256)
KIND[71] = 1
KIND[42] = 3
KIND[43] = 5
KIND[66] = 2
KIND[80] = 4
KIND = bytes(KIND)


def solve_level(rows, width):
    bitslist = BITS
    dirs = DIRS
    floorbits = 0
    goalbits = 0
    boxbits = 0
    player = 0
    isfloor = bytearray(256)

    for rowno, rowdata in enumerate(rows):
        pos = rowno * STRIDE
        bit = 1 << pos
        for ch in rowdata:
            if ch != 35:
                floorbits |= bit
                isfloor[pos] = 1
                kind = KIND[ch]
                if kind:
                    if kind & 1:
                        goalbits |= bit
                    if kind & 2:
                        boxbits |= bit
                    if kind & 4:
                        player = pos
            pos += 1
            bit <<= 1

    if boxbits == 0 or boxbits & ~goalbits == 0:
        return 0
    boxcount = boxbits.bit_count()
    if boxcount > goalbits.bit_count():
        return -1

    goaldists = []
    bits = goalbits
    while bits:
        low = bits & -bits
        goalpos = low.bit_length() - 1
        bits ^= low
        gd = bytearray([120]) * 256
        gd[goalpos] = 0
        q = [goalpos]
        qi = 0
        while qi < len(q):
            at = q[qi]
            qi += 1
            nextdist = gd[at] + 1
            for d in dirs:
                src = at - d
                stand = src - d
                if isfloor[src] and isfloor[stand] and gd[src] == 120:
                    gd[src] = nextdist
                    q.append(src)
        goaldists.append(gd)

    dist = bytearray([120]) * 256
    candidates = [()] * 256
    bits = floorbits
    while bits:
        low = bits & -bits
        pos = low.bit_length() - 1
        bits ^= low
        here = []
        nearest = 120
        for goalno, gd in enumerate(goaldists):
            cost = gd[pos]
            if cost < nearest:
                nearest = cost
            if cost != 120:
                here.append((cost, goalno))
        dist[pos] = nearest
        here.sort()
        candidates[pos] = tuple(here[:boxcount])

    bits = boxbits
    while bits:
        low = bits & -bits
        if dist[low.bit_length() - 1] == 120:
            return -1
        bits ^= low

    hcache = {}

    def heur_of(boxes):
        cached = hcache.get(boxes)
        if cached is not None:
            return cached
        positions = []
        bits = boxes
        while bits:
            low = bits & -bits
            positions.append(candidates[low.bit_length() - 1])
            bits ^= low
        count = len(positions)
        if count == 1:
            bestmatch = positions[0][0][0] if positions[0] else 999
        elif count == 2:
            bestmatch = 999
            for cost0, goal0 in positions[0]:
                for cost1, goal1 in positions[1]:
                    if goal0 != goal1 and cost0 + cost1 < bestmatch:
                        bestmatch = cost0 + cost1
        elif count == 3:
            cost0, goal0 = positions[0][0]
            cost1, goal1 = positions[1][0]
            cost2, goal2 = positions[2][0]
            if goal0 != goal1 and goal0 != goal2 and goal1 != goal2:
                bestmatch = cost0 + cost1 + cost2
            else:
                bestmatch = 999
                for cost0, goal0 in positions[0]:
                    for cost1, goal1 in positions[1]:
                        if goal0 == goal1:
                            continue
                        subtotal = cost0 + cost1
                        if subtotal >= bestmatch:
                            continue
                        for cost2, goal2 in positions[2]:
                            if (
                                goal2 != goal0
                                and goal2 != goal1
                                and subtotal + cost2 < bestmatch
                            ):
                                bestmatch = subtotal + cost2
        else:
            firstcost = 0
            firstused = 0
            distinct = True
            for row in positions:
                if not row:
                    distinct = False
                    break
                cost, goalno = row[0]
                if (firstused >> goalno) & 1:
                    distinct = False
                    break
                firstused |= 1 << goalno
                firstcost += cost
            if distinct:
                bestmatch = firstcost
            else:
                positions.sort(key=len)
                suffix = [0] * (count + 1)
                for i in range(count - 1, -1, -1):
                    suffix[i] = suffix[i + 1] + (positions[i][0][0] if positions[i] else 999)
                bestmatch = 999

                def assign(i, used, total):
                    nonlocal bestmatch
                    if total + suffix[i] >= bestmatch:
                        return
                    if i == count:
                        bestmatch = total
                        return
                    for cost, goalno in positions[i]:
                        if not (used >> goalno) & 1:
                            newtotal = total + cost
                            if newtotal + suffix[i + 1] < bestmatch:
                                assign(i + 1, used | (1 << goalno), newtotal)

                assign(0, 0, 0)
        hcache[boxes] = bestmatch
        return bestmatch

    def reachable(start, boxes):
        openbits = floorbits & ~boxes
        seen = BITS[start]
        while True:
            newseen = seen | (
                ((seen << 1) | (seen >> 1) | (seen << 11) | (seen >> 11))
                & openbits
            )
            if newseen == seen:
                return seen
            seen = newseen

    reach = reachable(player, boxbits)
    firstplayer = (reach & -reach).bit_length() - 1
    startkey = (boxbits << 8) | firstplayer
    regioncache = {boxbits: [(reach, firstplayer)]}

    def canon_region(boxes, startbit, start):
        regions = regioncache.get(boxes)
        if regions is not None:
            for regionbits, regionplayer in regions:
                if regionbits & startbit:
                    return regionbits, regionplayer
        regionbits = reachable(start, boxes)
        regionplayer = (regionbits & -regionbits).bit_length() - 1
        if regions is None:
            regioncache[boxes] = [(regionbits, regionplayer)]
        else:
            regions.append((regionbits, regionplayer))
        return regionbits, regionplayer

    heur = heur_of(boxbits)
    if heur == 999:
        return -1

    best = {startkey: 0}
    lazybest = {}
    heap = [(heur << 6, startkey, reach, 0)]
    closed = set()
    pop = heappop
    push = heappush

    while heap:
        priority, state, reach, depth = pop(heap)
        if not reach:
            if lazybest.get(state) != depth:
                continue
            boxes = state >> 8
            endpoint = state & 255
            reach, canonplayer = canon_region(boxes, bitslist[endpoint], endpoint)
            state = (boxes << 8) | canonplayer
            olddepth = best.get(state)
            if olddepth is None or depth < olddepth:
                best[state] = depth
        if state in closed or best.get(state) != depth:
            continue
        closed.add(state)
        boxes = state >> 8
        if boxes & ~goalbits == 0:
            return depth
        boxwalk = boxes
        while boxwalk:
            boxbit = boxwalk & -boxwalk
            box = boxbit.bit_length() - 1
            boxwalk ^= boxbit
            for d in dirs:
                stand = box - d
                dest = box + d
                destbit = bitslist[dest]
                if (
                    reach & bitslist[stand]
                    and not boxes & destbit
                    and dist[dest] != 120
                ):
                    newboxes = boxes ^ boxbit ^ destbit
                    newdepth = depth + 1
                    newreach = 0
                    newplayer = 0
                    regions = regioncache.get(newboxes)
                    if regions is not None:
                        for regionbits, regionplayer in regions:
                            if regionbits & boxbit:
                                newreach = regionbits
                                newplayer = regionplayer
                                break
                    if newreach:
                        newstate = (newboxes << 8) | newplayer
                        if newdepth >= best.get(newstate, 999):
                            continue
                    else:
                        newstate = (newboxes << 8) | box
                        if newdepth >= lazybest.get(newstate, 999):
                            continue
                    newheur = heur_of(newboxes)
                    if newheur == 999 or newdepth + newheur > 40:
                        continue
                    if newreach:
                        best[newstate] = newdepth
                    else:
                        lazybest[newstate] = newdepth
                    push(
                        heap,
                        (
                            ((newdepth + newheur) << 6) - newdepth,
                            newstate,
                            newreach,
                            newdepth,
                        ),
                    )

    return -1


def solve_batch(data):
    tokens = data.split()
    count = int(tokens[0])
    at = 1
    answers = []
    for _ in range(count):
        height = int(tokens[at])
        width = int(tokens[at + 1])
        at += 2
        rows = tokens[at : at + height]
        at += height
        answers.append(str(solve_level(rows, width)))
    return ("\n".join(answers) + "\n").encode()


def main():
    name = os.listdir("/input")[0]
    case = name[:-3] if name.endswith(".in") else name
    with open("/input/" + name, "rb") as f:
        data = f.read()
    result = solve_batch(data)
    with open("/output/" + case + ".out", "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
