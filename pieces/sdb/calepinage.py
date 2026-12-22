# Calepinage du mélaminé de la salle de bain : range les pièces dans les panneaux du commerce, au moins cher.
#
# Coupe guillotine en deux temps, comme à la scie sur rail ou au magasin : on refend le panneau en bandes sur sa
# longueur, puis on tronçonne chaque bande ; dans une bande, des pièces plus étroites peuvent s'empiler. Rangement
# « premier qui convient, du plus grand au plus petit », en essayant les deux sens de chaque pièce. Pour chaque panneau
# acheté, on essaie chaque format seul, puis un mélange (chaque nouveau panneau est le moins cher qui reçoit la pièce
# suivante), et on garde le moins cher. Comme l'ordre de rangement compte, on rejoue chaque essai sur ESSAIS ordres
# légèrement mélangés (tirage fixe : le résultat ne change pas d'une génération à l'autre).
# Les pièces, les panneaux et leurs prix sont donnés par la fiche du meuble (meubles/meuble_haut.py).

import random

TRAIT = 4               # trait de scie, mm
MARGE = 0               # tablettes et plans : chants d'usine finis, pas de délignage
ESSAIS = 1500


def pieces(debit, stock):
    """Pièces à découper (mm) par panneau acheté : liste de (rep, longueur, largeur)."""
    r = {}
    for p in debit:
        if p["mat"] in stock:
            r.setdefault(stock[p["mat"]], []).extend((p["rep"], p["L"], p["l"]) for _ in range(p["q"]))
    return r


class Bande:
    def __init__(self, y, h, longueur):
        self.y, self.h, self.x, self.lmax, self.cols = y, h, 0, longueur, []

    def place(self, rep, a, b):
        """Place une pièce a (le long de la bande) × b (en travers) ; renvoie True si elle tient."""
        if b > self.h:
            return False
        for col in self.cols:                     # empiler dans une colonne existante
            if a <= col["l"] and col["y"] + b <= self.h:
                col["p"].append((rep, col["x"], self.y + col["y"], a, b))
                col["y"] += b + TRAIT
                return True
        if self.x + a > self.lmax:
            return False
        self.cols.append(dict(x=self.x, l=a, y=b + TRAIT, p=[(rep, self.x, self.y, a, b)]))
        self.x += a + TRAIT
        return True


class Panneau:
    def __init__(self, fmt):
        self.fmt, self.L, self.l, self.bandes = fmt, fmt["L"] - MARGE, fmt["l"] - MARGE, []
        self.y = 0

    def place(self, rep, L, l):
        sens = sorted({(L, l), (l, L)}, key=lambda s: -s[0])
        for b in self.bandes:
            for a, w in sens:
                if b.place(rep, a, w):
                    return True
        # nouvelle bande : la plus étroite possible
        for a, w in sorted(sens, key=lambda s: s[1]):
            if a <= self.L and self.y + w <= self.l:
                b = Bande(self.y, w, self.L)
                b.place(rep, a, w)
                self.bandes.append(b)
                self.y += w + TRAIT
                return True
        return False

    def poses(self):
        return [q for b in self.bandes for c in b.cols for q in c["p"]]

    def taux(self):
        return sum(a * b for _, _, _, a, b in self.poses()) / (self.fmt["L"] * self.fmt["l"])


def range_(tri, formats):
    """Range les pièces dans l'ordre donné, chaque nouveau panneau est le
    moins cher des formats qui reçoivent la pièce. None si une pièce ne tient dans aucun format."""
    panneaux = []
    for rep, a, b in tri:
        if any(p.place(rep, a, b) for p in panneaux):
            continue
        for fmt in sorted(formats, key=lambda x: x["prix"]):
            p = Panneau(fmt)
            if p.place(rep, a, b):
                panneaux.append(p)
                break
        else:
            return None
    return panneaux


def melanges(liste):
    """Ordres de rangement : du plus grand au plus petit, puis ESSAIS variantes où l'on échange des voisins."""
    tri = sorted(liste, key=lambda p: (-max(p[1], p[2]), -min(p[1], p[2])))
    ordres = [tri]
    hasard = random.Random(1)
    for _ in range(ESSAIS if len(tri) > 1 else 0):
        o = list(tri)
        for _ in range(len(o) // 3):
            i = hasard.randrange(len(o) - 1)
            j = min(len(o) - 1, i + hasard.randint(1, 4))
            o[i], o[j] = o[j], o[i]
        ordres.append(o)
    return ordres


def calepinage(debit, panneaux, stock):
    """`debit` : lignes (rep, mat, q, L, l en mm) ; `stock` : matériau → clé de `panneaux` ; `panneaux` : formats vendus.
    Par panneau acheté : la solution retenue (la moins chère) et l'examen des formats proposés."""
    r = {}
    for cle_stock, liste in pieces(debit, stock).items():
        formats = panneaux[cle_stock]
        essais = [(f"{fmt['L']} × {fmt['l']} seul", [fmt]) for fmt in formats]
        if len(formats) > 1:
            essais.append(("mélange de formats", formats))
        res = []
        ordres = melanges(liste)
        for nom, fmts in essais:
            best = None
            for o in ordres:
                ps = range_(o, fmts)
                if ps is None:
                    break
                cle = (sum(p.fmt["prix"] for p in ps), len(ps))
                if best is None or cle < best[0]:
                    best = (cle, ps)
            res.append(dict(nom=nom, n=None) if best is None else
                       dict(nom=nom, n=len(best[1]), prix=best[0][0], panneaux=best[1]))
        ok = [e for e in res if e["n"]]
        assert ok, f"aucun format ne convient pour {cle_stock}"
        r[cle_stock] = dict(retenu=min(ok, key=lambda e: (e["prix"], e["n"])), essais=res)
    return r
