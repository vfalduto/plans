"""La place d'un meuble dans la chambre. Une fiche (meubles/) décrit le meuble dans son propre repère : x du mur vers la pièce,
y le long du mur, z depuis le sol. Ici, on le pose contre n'importe quel mur, et ses boîtes passent dans le repère de la
pièce (x vers l'est, y vers le sud). Même forme que la pose de l'entrée ; commun/meuble.py ne sait que décaler un meuble."""
from dataclasses import dataclass


def net(v):
    """Au millième, sans « .0 » : une cote ronde s'écrit « 160 » dans les dessins."""
    v = round(v, 3)
    return int(v) if v == int(v) else v


@dataclass(frozen=True)
class Pose:
    """`long` : l'axe de la pièce que suit la longueur (« x » ou « y ») ; `debut` : où elle commence ; `mur` : le nu du mur
    derrière le meuble ; `sens` : 1 si le meuble avance vers les x ou y croissants, -1 sinon."""
    long: str
    debut: float
    mur: float
    sens: int

    def point(self, x, y):
        le_long, avant = self.debut + y, self.mur + self.sens * x
        return (le_long, avant) if self.long == "x" else (avant, le_long)

    def boite(self, x, y, z):
        """(x0, x1, y0, y1, z0, z1) dans la pièce."""
        (xa, ya), (xb, yb) = self.point(x[0], y[0]), self.point(x[1], y[1])
        return tuple(net(v) for v in (min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), *z))

    def emprise(self, x, y, z):
        """La même boîte, en dict x0, x1, y0, y1, z0, z1, comme les meubles de document.py ; pas de z0 au sol."""
        d = dict(zip(("x0", "x1", "y0", "y1", "z0", "z1"), self.boite(x, y, z)))
        return d if d["z0"] else {k: v for k, v in d.items() if k != "z0"}
