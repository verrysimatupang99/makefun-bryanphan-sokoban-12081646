import os
from _heapq import heappop, heappush

STRIDE = 11
SIZE = 136
BITS = [1 << i for i in range(SIZE)]
PUSHES = [None] * SIZE

KIND = bytearray(128)
KIND[71] = 1
KIND[42] = 3
KIND[43] = 5
KIND[66] = 2
KIND[80] = 4
KIND = bytes(KIND)


def solve_level(rows):
    bitslist = BITS
    floorbits = goalbits = boxbits = 0
    player = 0
    height = len(rows)
    width = len(rows[0])

    for rowno in range(1, height - 1):
        rowdata = rows[rowno]
        pos = rowno * STRIDE + 1
        bit = 1 << pos
        for col in range(1, width - 1):
            ch = rowdata[col]
            if ch != 35:
                floorbits |= bit
                kind = KIND[ch]
                if kind & 1:
                    goalbits |= bit
                if kind & 2:
                    boxbits |= bit
                if kind & 4:
                    player = pos
            pos += 1
            bit <<= 1

    cellrow = (1 << width) - 1
    rowmask = (1 << (width - 1)) - 1
    allbits = anchorbits = 0
    for rowno in range(height):
        allbits |= cellrow << (rowno * STRIDE)
        if rowno < height - 1:
            anchorbits |= rowmask << (rowno * STRIDE)
    wallbits = allbits & ~floorbits

    if boxbits == 0 or boxbits & ~goalbits == 0:
        return 0
    boxcount = boxbits.bit_count()
    if boxcount > goalbits.bit_count():
        return -1

    maskup = floorbits & (floorbits >> STRIDE)
    maskdown = floorbits & (floorbits << STRIDE)
    maskleft = floorbits & (floorbits >> 1)
    maskright = floorbits & (floorbits << 1)

    def wavefronts(startbits):
        frontier = seen = startbits
        layers = [startbits]
        while frontier:
            expanded = (
                ((frontier >> STRIDE) & maskdown)
                | ((frontier << STRIDE) & maskup)
                | ((frontier >> 1) & maskright)
                | ((frontier << 1) & maskleft)
            )
            frontier = expanded & ~seen
            if frontier:
                layers.append(frontier)
                seen |= frontier
        return layers, seen

    dist = bytearray([120]) * SIZE
    if boxcount == 1:
        neargoal, livebits = wavefronts(goalbits)
        for cost, layer in enumerate(neargoal):
            bits = layer
            while bits:
                low = bits & -bits
                dist[low.bit_length() - 1] = cost
                bits ^= low
        candidates = ()
    else:
        alllayers = []
        livebits = 0
        bits = goalbits
        while bits:
            low = bits & -bits
            layers, seen = wavefronts(bitslist[low.bit_length() - 1])
            alllayers.append(layers)
            livebits |= seen
            bits ^= low

        candidates = [[] for _ in range(SIZE)]
        maxdist = max(len(layers) for layers in alllayers)
        livecount = livebits.bit_count()
        filled = 0
        for cost in range(maxdist):
            for goalno, layers in enumerate(alllayers):
                if cost >= len(layers):
                    continue
                bits = layers[cost]
                while bits:
                    low = bits & -bits
                    pos = low.bit_length() - 1
                    bits ^= low
                    if dist[pos] == 120:
                        dist[pos] = cost
                    row = candidates[pos]
                    if len(row) < boxcount:
                        row.append((cost, goalno))
                        if len(row) == boxcount:
                            filled += 1
            if filled == livecount:
                break

    if boxbits & ~livebits:
        return -1

    hcache = {}

    def heur_of(boxes):
        if boxcount == 1:
            cost = dist[(boxes & -boxes).bit_length() - 1]
            return 999 if cost == 120 else cost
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
        if count == 2:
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
                            break
                        for cost2, goal2 in positions[2]:
                            if goal2 != goal0 and goal2 != goal1 and subtotal + cost2 < bestmatch:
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
                bestmatch = 999
                rows0, rows1, rows2, rows3 = positions
                for cost0, goal0 in rows0:
                    if cost0 >= bestmatch:
                        break
                    for cost1, goal1 in rows1:
                        sub1 = cost0 + cost1
                        if sub1 >= bestmatch:
                            break
                        if goal1 == goal0:
                            continue
                        for cost2, goal2 in rows2:
                            sub2 = sub1 + cost2
                            if sub2 >= bestmatch:
                                break
                            if goal2 == goal0 or goal2 == goal1:
                                continue
                            for cost3, goal3 in rows3:
                                sub3 = sub2 + cost3
                                if sub3 >= bestmatch:
                                    break
                                if goal3 != goal0 and goal3 != goal1 and goal3 != goal2:
                                    bestmatch = sub3
        hcache[boxes] = bestmatch
        return bestmatch

    def reachable(start, boxes):
        openbits = floorbits & ~boxes
        seen = bitslist[start]
        while True:
            newseen = seen | (
                ((seen << 1) | (seen >> 1) | (seen << STRIDE) | (seen >> STRIDE))
                & openbits
            )
            if newseen == seen:
                return seen
            seen = newseen

    reach = reachable(player, boxbits)
    firstplayer = (reach & -reach).bit_length() - 1
    startkey = (boxbits << 8) | firstplayer
    regioncache = {boxbits: (reach, firstplayer)}

    def canon_region(boxes, startbit, start):
        regions = regioncache.get(boxes)
        if type(regions) is tuple:
            if regions[0] & startbit:
                return regions
        elif regions is not None:
            for regionbits, regionplayer in regions:
                if regionbits & startbit:
                    return regionbits, regionplayer
        regionbits = reachable(start, boxes)
        regionplayer = (regionbits & -regionbits).bit_length() - 1
        if regions is None:
            regioncache[boxes] = (regionbits, regionplayer)
        elif type(regions) is tuple:
            regioncache[boxes] = [regions, (regionbits, regionplayer)]
        else:
            regions.append((regionbits, regionplayer))
        return regionbits, regionplayer

    heur = heur_of(boxbits)
    if heur == 999 or heur > 40:
        return -1

    best = {startkey: 0}
    heap = [(heur << 6, startkey, reach, 0)]
    pop = heappop
    push = heappush
    bestget = best.get
    regionget = regioncache.get
    pushes = PUSHES

    while heap:
        priority, state, reach, depth = pop(heap)
        if bestget(state) != depth:
            continue
        if not reach:
            boxes = state >> 8
            endpoint = state & 255
            reach, canonplayer = canon_region(boxes, bitslist[endpoint], endpoint)
            state = (boxes << 8) | canonplayer
            olddepth = bestget(state)
            if olddepth is None or depth < olddepth:
                best[state] = depth
        if bestget(state) != depth:
            continue
        boxes = state >> 8
        blocked = boxes | wallbits
        full2 = blocked & (blocked >> 1) & (blocked >> STRIDE) & (blocked >> (STRIDE + 1)) & anchorbits
        if full2 and (
            (full2 | (full2 << 1) | (full2 << STRIDE) | (full2 << (STRIDE + 1)))
            & boxes
            & ~goalbits
        ):
            continue
        est = (priority - 63 * depth) >> 6
        heur = heur_of(boxes)
        if heur == 999 or depth + heur > 40:
            continue
        if heur != est:
            push(heap, (((depth + heur) << 6) - depth, state, reach, depth))
            continue
        if boxes & ~goalbits == 0:
            return depth

        sumdist = 0
        boxdata = []
        distwalk = boxes
        while distwalk:
            boxbit = distwalk & -distwalk
            box = boxbit.bit_length() - 1
            boxdist = dist[box]
            sumdist += boxdist
            boxdata.append((boxbit, box, boxdist))
            distwalk ^= boxbit

        baseheur = heur - 1
        freebits = livebits & ~boxes
        newdepth = depth + 1
        for boxbit, box, boxdist in boxdata:
            pushtests = pushes[box]
            if pushtests is None:
                pushtests = (
                    (boxbit << STRIDE, boxbit >> STRIDE, box - STRIDE),
                    (boxbit >> STRIDE, boxbit << STRIDE, box + STRIDE),
                    (boxbit << 1, boxbit >> 1, box - 1),
                    (boxbit >> 1, boxbit << 1, box + 1),
                )
                pushes[box] = pushtests
            for standbit, destbit, dest in pushtests:
                if reach & standbit and freebits & destbit:
                    newboxes = boxes ^ boxbit ^ destbit
                    newreach = 0
                    newplayer = 0
                    regions = regionget(newboxes)
                    if type(regions) is tuple:
                        if regions[0] & boxbit:
                            newreach, newplayer = regions
                    elif regions is not None:
                        for regionbits, regionplayer in regions:
                            if regionbits & boxbit:
                                newreach = regionbits
                                newplayer = regionplayer
                                break
                    if newreach:
                        newstate = (newboxes << 8) | newplayer
                    else:
                        newstate = (newboxes << 8) | box
                    if newdepth >= bestget(newstate, 999):
                        continue
                    lowheur = baseheur
                    childsum = sumdist + dist[dest] - boxdist
                    if childsum > lowheur:
                        lowheur = childsum
                    if newdepth + lowheur > 40:
                        continue
                    best[newstate] = newdepth
                    push(
                        heap,
                        (
                            ((newdepth + lowheur) << 6) - newdepth,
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
        at += 2
        rows = tokens[at : at + height]
        at += height
        answers.append(str(solve_level(rows)))
    return ("\n".join(answers) + "\n").encode()


def main():
    name = os.listdir("/input")[0]
    case = name[:-3] if name.endswith(".in") else name
    with open("/input/" + name, "rb") as source:
        data = source.read()
    with open("/output/" + case + ".out", "wb") as target:
        target.write(solve_batch(data))


if __name__ == "__main__":
    main()
