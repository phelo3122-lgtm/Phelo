"""Images clés à calculer : espacées quand la caméra bouge peu, serrées pendant le recul."""
import sys

import prise


def cles(serre=3, debut=8, fin=12):
    n = round(prise.DUREE * prise.FPS)
    return sorted({*range(0, 41, debut), *range(40, 143, serre), *range(142, n, fin), n})


if __name__ == "__main__":
    print(*cles(*map(int, sys.argv[1:])))
