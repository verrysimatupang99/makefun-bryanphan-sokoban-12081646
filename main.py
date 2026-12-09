import os
from _heapq import heappop, heappush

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
        pos = rowno * 11 + 1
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
        allbits |= cellrow << (rowno * 11)
        if rowno < height - 1:
            anchorbits |= rowmask << (rowno * 11)
    wallbits = allbits & ~floorbits

    if boxbits == 0 or boxbits & ~goalbits == 0:
        return 0
    boxcount = boxbits.bit_count()
    if boxcount > goalbits.bit_count():
        return -1

    def wavefronts(startbits):
        frontier = seen = startbits
        layers = [startbits]
        while frontier:
            expanded = floorbits & (
                ((frontier >> 11) & (floorbits << 11))
                | ((frontier << 11) & (floorbits >> 11))
                | ((frontier >> 1) & (floorbits << 1))
                | ((frontier << 1) & (floorbits >> 1))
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

    def heur_of(packed):
        if boxcount == 1:
            cost = dist[packed]
            return 999 if cost == 120 else cost
        cached = hcache.get(packed)
        if cached is not None:
            return cached
        if boxcount == 2:
            rows0 = candidates[packed & 255]
            rows1 = candidates[(packed >> 8) & 255]
            cost0, goal0 = rows0[0]
            cost1, goal1 = rows1[0]
            if goal0 != goal1:
                bestmatch = cost0 + cost1
            else:
                bestmatch = 999
                for cost0, goal0 in rows0:
                    if cost0 >= bestmatch:
                        break
                    for cost1, goal1 in rows1:
                        if goal0 != goal1 and cost0 + cost1 < bestmatch:
                            bestmatch = cost0 + cost1
        elif boxcount == 3:
            rows0 = candidates[packed & 255]
            rows1 = candidates[(packed >> 8) & 255]
            rows2 = candidates[(packed >> 16) & 255]
            cost0, goal0 = rows0[0]
            cost1, goal1 = rows1[0]
            cost2, goal2 = rows2[0]
            if goal0 != goal1 and goal0 != goal2 and goal1 != goal2:
                bestmatch = cost0 + cost1 + cost2
            else:
                bestmatch = 999
                for cost0, goal0 in rows0:
                    if cost0 >= bestmatch:
                        break
                    for cost1, goal1 in rows1:
                        if goal0 == goal1:
                            continue
                        subtotal = cost0 + cost1
                        if subtotal >= bestmatch:
                            break
                        for cost2, goal2 in rows2:
                            if goal2 != goal0 and goal2 != goal1 and subtotal + cost2 < bestmatch:
                                bestmatch = subtotal + cost2
        else:
            rows0 = candidates[packed & 255]
            rows1 = candidates[(packed >> 8) & 255]
            rows2 = candidates[(packed >> 16) & 255]
            rows3 = candidates[(packed >> 24) & 255]
            cost0, goal0 = rows0[0]
            cost1, goal1 = rows1[0]
            cost2, goal2 = rows2[0]
            cost3, goal3 = rows3[0]
            if (
                goal0 != goal1
                and goal0 != goal2
                and goal0 != goal3
                and goal1 != goal2
                and goal1 != goal3
                and goal2 != goal3
            ):
                bestmatch = cost0 + cost1 + cost2 + cost3
            else:
                bestmatch = 999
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
        hcache[packed] = bestmatch
        return bestmatch

    def reachable(start, boxes):
        openbits = floorbits & ~boxes
        seen = bitslist[start]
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
    packedboxes = 0
    packwalk = boxbits
    packshift = 0
    while packwalk:
        low = packwalk & -packwalk
        packedboxes |= (low.bit_length() - 1) << packshift
        packshift += 8
        packwalk ^= low
    startkey = (packedboxes << 8) | firstplayer
    regioncache = {packedboxes: (reach, firstplayer)}

    def canon_region(packed, boxes, startbit, start):
        regions = regioncache.get(packed)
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
            regioncache[packed] = (regionbits, regionplayer)
        elif type(regions) is tuple:
            regioncache[packed] = [regions, (regionbits, regionplayer)]
        else:
            regions.append((regionbits, regionplayer))
        return regionbits, regionplayer

    heur = heur_of(packedboxes)
    if heur == 999 or heur > 40:
        return -1

    best = {startkey: 0}
    heap = [((heur << 12), 0, startkey, boxbits, reach, 0, heur)]
    serial = 0
    pop = heappop
    push = heappush
    bestget = best.get
    regionget = regioncache.get
    pushes = PUSHES

    while heap:
        priority, order, state, boxes, reach, depth, est = pop(heap)
        if bestget(state) != depth:
            continue
        packed = state >> 8
        if not reach:
            endpoint = state & 255
            reach, canonplayer = canon_region(packed, boxes, bitslist[endpoint], endpoint)
            state = (packed << 8) | canonplayer
            olddepth = bestget(state)
            if olddepth is None or depth < olddepth:
                best[state] = depth
        if bestget(state) != depth:
            continue
        blocked = boxes | wallbits
        full2 = blocked & (blocked >> 1) & (blocked >> 11) & (blocked >> (11 + 1)) & anchorbits
        if full2 and (
            (full2 | (full2 << 1) | (full2 << 11) | (full2 << (11 + 1)))
            & boxes
            & ~goalbits
        ):
            continue
        heur = heur_of(packed)
        if heur == 999 or depth + heur > 40:
            continue
        if heur != est:
            serial += 1
            push(heap, (((depth + heur) << 12) - (depth << 6), serial, state, boxes, reach, depth, heur))
            continue
        if boxes & ~goalbits == 0:
            return depth

        if boxcount == 1:
            positions = (packed,)
        elif boxcount == 2:
            positions = (packed & 255, (packed >> 8) & 255)
        elif boxcount == 3:
            positions = (packed & 255, (packed >> 8) & 255, (packed >> 16) & 255)
        else:
            positions = (
                packed & 255,
                (packed >> 8) & 255,
                (packed >> 16) & 255,
                (packed >> 24) & 255,
            )
        sumdist = 0
        boxdata = []
        for index in range(boxcount):
            box = positions[index]
            boxbit = bitslist[box]
            boxdist = dist[box]
            sumdist += boxdist
            boxdata.append((index, boxbit, box, boxdist))

        baseheur = heur - 1
        freebits = livebits & ~boxes
        newdepth = depth + 1
        for index, boxbit, box, boxdist in boxdata:
            pushtests = pushes[box]
            if pushtests is None:
                pushtests = (
                    (boxbit << 11, boxbit >> 11, box - 11),
                    (boxbit >> 11, boxbit << 11, box + 11),
                    (boxbit << 1, boxbit >> 1, box - 1),
                    (boxbit >> 1, boxbit << 1, box + 1),
                )
                pushes[box] = pushtests
            for standbit, destbit, dest in pushtests:
                if reach & standbit and freebits & destbit:
                    newboxes = boxes ^ boxbit ^ destbit
                    if boxcount == 1:
                        newpacked = dest
                    elif boxcount == 2:
                        other = positions[1] if index == 0 else positions[0]
                        if dest < other:
                            newpacked = dest | (other << 8)
                        else:
                            newpacked = other | (dest << 8)
                    elif boxcount == 3:
                        if index == 0:
                            other0 = positions[1]
                            other1 = positions[2]
                        elif index == 1:
                            other0 = positions[0]
                            other1 = positions[2]
                        else:
                            other0 = positions[0]
                            other1 = positions[1]
                        if dest < other0:
                            newpacked = dest | (other0 << 8) | (other1 << 16)
                        elif dest < other1:
                            newpacked = other0 | (dest << 8) | (other1 << 16)
                        else:
                            newpacked = other0 | (other1 << 8) | (dest << 16)
                    else:
                        if index == 0:
                            other0 = positions[1]
                            other1 = positions[2]
                            other2 = positions[3]
                        elif index == 1:
                            other0 = positions[0]
                            other1 = positions[2]
                            other2 = positions[3]
                        elif index == 2:
                            other0 = positions[0]
                            other1 = positions[1]
                            other2 = positions[3]
                        else:
                            other0 = positions[0]
                            other1 = positions[1]
                            other2 = positions[2]
                        if dest < other0:
                            newpacked = dest | (other0 << 8) | (other1 << 16) | (other2 << 24)
                        elif dest < other1:
                            newpacked = other0 | (dest << 8) | (other1 << 16) | (other2 << 24)
                        elif dest < other2:
                            newpacked = other0 | (other1 << 8) | (dest << 16) | (other2 << 24)
                        else:
                            newpacked = other0 | (other1 << 8) | (other2 << 16) | (dest << 24)
                    newreach = 0
                    newplayer = 0
                    regions = regionget(newpacked)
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
                        newstate = (newpacked << 8) | newplayer
                    else:
                        newstate = (newpacked << 8) | box
                    if newdepth >= bestget(newstate, 999):
                        continue
                    lowheur = baseheur
                    childsum = sumdist + dist[dest] - boxdist
                    if childsum > lowheur:
                        lowheur = childsum
                    if newdepth + lowheur > 40:
                        continue
                    best[newstate] = newdepth
                    serial += 1
                    push(
                        heap,
                        (
                            ((newdepth + lowheur) << 12) - (newdepth << 6)
                            + 63 - min(childsum, 63),
                            serial,
                            newstate,
                            newboxes,
                            newreach,
                            newdepth,
                            lowheur,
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
