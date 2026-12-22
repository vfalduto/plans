"""La place d'un meuble dans le couloir. Une fiche (meubles/) décrit le meuble dans son propre repère : x du mur vers la
pièce, y le long du mur, z depuis le sol. Ici, on le pose contre n'importe quel mur, et ses boîtes passent dans le repère
du couloir (x vers l'est, y vers le sud). commun/meuble.py ne sait que décaler un meuble, pas le tourner."""
import math
from dataclasses import dataclass

from pieces.entree.piece import Bloc


@dataclass(frozen=True)
class Pose:
    """`long` : l'axe du couloir que suit la longueur (« x » ou « y ») ; `debut` : où elle commence ; `mur` : le nu du mur
    derrière le meuble ; `sens` : 1 si le meuble avance vers les x ou y croissants, -1 sinon."""
    long: str
    debut: float
    mur: float
    sens: int

    def point(self, x, y):
        le_long, avant = self.debut + y, self.mur + self.sens * x
        return (le_long, avant) if self.long == "x" else (avant, le_long)

    def boite(self, x, y, z):
        """(x0, x1, y0, y1, z0, z1) dans le couloir."""
        (xa, ya), (xb, yb) = self.point(x[0], y[0]), self.point(x[1], y[1])
        return tuple(round(v, 3) for v in (min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), *z))

    def bloc(self, role, nom, x, y, z, etiq="", arrondi=0, mur=""):
        return Bloc(role, nom, *self.boite(x, y, z), etiq, arrondi, mur=mur)

    def poignee(self, nom, x, y, z):
        return (nom, *self.boite(x, y, z))


@dataclass(frozen=True)
class Abattant:
    """Porte qui s'abat vers la pièce, charnière en bas : axe le long du mur, à (x, z)."""
    nom: str
    x: float
    z: float
    angle: float
    mot: str = "ouvert"

    def deplacer(self, bornes, part=1):
        """La boîte droite qui contient l'abattant ouvert."""
        (x0, x1), y, (z0, z1) = bornes
        a = math.radians(self.angle * part)
        pts = [(self.x + (x - self.x) * math.cos(a) + (z - self.z) * math.sin(a),
                self.z + (z - self.z) * math.cos(a) - (x - self.x) * math.sin(a)) for x in (x0, x1) for z in (z0, z1)]
        xs, zs = zip(*pts)
        return (min(xs), max(xs)), y, (min(zs), max(zs))
