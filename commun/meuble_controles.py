"""Contrôles d'un meuble (commun/meuble.py) : panneaux, chevauchements, ouvertures, flèche, cotes supposées.

Trois niveaux : « bloquant » (le meuble ne se fait pas tel quel), « verifier » (à vérifier sur place avant de couper),
« conseil ». Un contrôle passé donne une ligne « ok », pour que la page dise ce qui a été regardé. Aucun contrôle
n'arrête la construction de la page. Ils aident à éviter les erreurs, sans remplacer un mètre.
"""
import math
from dataclasses import dataclass, replace

from commun.meuble import PHYSIQUE, Coulissante, Porte, Tiroir, chiffrage, cote, cote_juste

NIVEAUX = {"bloquant": "Bloquant", "verifier": "À vérifier sur place", "conseil": "Conseil", "ok": "Contrôlé, rien à signaler"}
JEU = 0.1                    # cm : deux pièces qui se frôlent ne se cognent pas
PAS = 1                      # degré, ouverture d'une porte
MARGE = 1                    # cm : ce qu'une butée doit laisser au moins entre la porte et le mur
_EC5 = ("Eurocode 5, 7.2 : flèche finale de l/150 à l/300, tableau 9.3", PHYSIQUE["melamine"]["source"][1])
_SAG = ("Sagulator : 0,02 pouce par pied, soit l/600", "https://woodbin.com/calcs/sagulator/")


@dataclass(frozen=True)
class Alerte:
    niveau: str
    titre: str
    detail: str
    sources: tuple = ()      # (texte, adresse)


@dataclass(frozen=True)
class Obstacle:
    """Un mur ou un meuble voisin, dans le repère de la pièce ; `quand` : la disposition où il est là (« table ouverte »),
    vide s'il y est toujours."""
    nom: str
    x: tuple
    y: tuple
    z: tuple
    quand: str = ""


def _croise(a, b, jeu=1e-6):
    return all(min(a1, b1) - max(a0, b0) > jeu for (a0, a1), (b0, b1) in zip(a, b))


def _polygone_croise(coins, x, y, jeu):
    """Un quadrilatère tourné et un rectangle droit se croisent de plus de `jeu`."""
    return _quadrilateres_croisent([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], coins, jeu)


def _quadrilateres_croisent(a, b, jeu):
    """Deux rectangles tournés, donnés par leurs coins (axes séparateurs)."""
    for q in (a, b):
        for (ax, ay), (bx, by) in ((q[0], q[1]), (q[1], q[2])):
            n = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / n, (by - ay) / n
            pa, pb = ([px * ux + py * uy for px, py in pts] for pts in (a, b))
            if min(max(pa), max(pb)) - max(min(pa), min(pb)) <= jeu:
                return False
    return True


def _pieces_croisent(a, b):
    """Deux planches dont le bois se croise, meuble fermé ; l'une peut être de biais."""
    if not _croise(a.emprise, b.emprise):
        return False
    if a.angle or b.angle:
        return any(min(x[2][1], y[2][1]) - max(x[2][0], y[2][0]) > 1e-6
                   and _quadrilateres_croisent(a.coins(x), b.coins(y), 1e-6) for x in a.boites for y in b.boites)
    return any(_croise(x, y) for x in a.boites for y in b.boites)


def _placees(m, planches):
    """(planche, bornes dans la pièce), une fois par morceau d'une planche entaillée ; une planche de biais : son emprise."""
    dx, dy = m.position
    return [(p, ((x[0] + dx, x[1] + dx), (y[0] + dy, y[1] + dy), z))
            for p in planches for x, y, z in ((p.emprise,) if p.angle else p.boites)]


def _occupe(m, p, bornes, o):
    """La planche (à sa place : `bornes`) entre dans l'obstacle ; de biais, on regarde ses vrais coins."""
    if not _croise(bornes, (o.x, o.y, o.z), JEU) or not p.angle:
        return _croise(bornes, (o.x, o.y, o.z), JEU)
    dx, dy = m.position
    return any(min(b[2][1], o.z[1]) - max(b[2][0], o.z[0]) > JEU
               and _polygone_croise([(x + dx, y + dy) for x, y in p.coins(b)], o.x, o.y, JEU) for b in p.boites)


def _liste(noms, n=4):
    noms = list(dict.fromkeys(noms))
    return ", ".join(noms[:n]) + (f" et {len(noms) - n} autres" if len(noms) > n else "")


# ------------------------------------------------------------------ panneaux et volumes
def panneaux(m, ch):
    if not ch["ps"]:
        return []
    if not ch["refusees"]:
        return [Alerte("ok", "Les pièces tiennent dans les panneaux achetés",
                       f"{len(ch['ps'])} pièces, sens du fil et épaisseur compris.")]
    vues = {p["rep"]: p for p in ch["refusees"]}
    return [Alerte("bloquant", f"{p['nom']} ({rep}) : ne tient pas dans son panneau",
                   f"{cote(p['L'])} × {cote(p['l'])} × {cote(p['ep'])} dans {m.panneaux[p['panneau']]['nom']}. "
                   "Cette pièce manque dans les achats et dans le total.") for rep, p in vues.items()]


def chevauchements(m):
    """Paires de planches dont l'intersection a un volume, le meuble fermé."""
    ps = m.planches
    return [(a.nom, b.nom) for i, a in enumerate(ps) for b in ps[i + 1:] if _pieces_croisent(a, b)]


def volumes(m, obstacles):
    croisees = chevauchements(m)
    sortie = [Alerte("bloquant", f"{a} et {b} se traversent", "Deux pièces occupent la même place.")
              for a, b in croisees[:6]]
    if len(croisees) > 6:
        sortie.append(Alerte("bloquant", f"{len(croisees) - 6} autres paires se traversent", ""))
    if not croisees and len(m.planches) > 1:
        sortie.append(Alerte("ok", "Aucune pièce n'en traverse une autre", "Meuble fermé, toutes les paires comparées."))
    pris = {}
    for p, b in _placees(m, m.planches):
        for o in obstacles:
            if _occupe(m, p, b, o):
                pris.setdefault((o.nom, o.quand), []).append(p.nom)
    for (nom, quand), noms in pris.items():
        sortie.append(Alerte("conseil" if quand else "bloquant", f"Le meuble fermé occupe la place de : {nom}",
                             (f"{quand.capitalize()}. " if quand else "") + _liste(noms) + "."))
    if obstacles and not pris:
        sortie.append(Alerte("ok", "Le meuble fermé tient à sa place", "Ni mur ni meuble voisin dans son volume."))
    return sortie


# ------------------------------------------------------------------ ouvertures
def _butee_porte(porte, siennes, obstacle, angle_max=None, jeu=JEU):
    """L'angle où la porte touche l'obstacle ; None si elle s'ouvre en entier."""
    x, y, z = obstacle
    rayon = max(math.dist((porte.x, porte.y), c) for b in siennes for c in porte.coins(b, 0))
    loin = math.hypot(max(x[0] - porte.x, 0, porte.x - x[1]), max(y[0] - porte.y, 0, porte.y - y[1]))
    if loin >= rayon:
        return None
    for angle in range(PAS, int(angle_max or porte.angle) + 1, PAS):
        for b in siennes:
            if min(b[2][1], z[1]) - max(b[2][0], z[0]) > JEU and _polygone_croise(porte.coins(b, angle), x, y, jeu):
                return angle - PAS
    return None


def _butee_glisse(mob, siennes, touche):
    """La course (cm) où un tiroir ou une porte coulissante touche quelque chose ; None s'il va jusqu'au bout. `touche` :
    dit si une boîte déplacée touche."""
    for i in range(1, 51):
        if any(touche(mob.deplacer(b, i / 50)) for b in siennes):
            return round(abs(mob.course) * (i - 1) / 50, 1)
    return None


def _porte_devant(m, tiroir, obstacles, quand):
    """La porte qui cache un tiroir, ouverte autant qu'elle peut dans la disposition `quand` : (son nom, le test qui dit
    si une boîte la touche)."""
    dx, dy = m.position
    porte = next(x for x in m.mobiles if x.nom == tiroir.derriere)
    siennes = [b for p, b in _placees(m, m.planches) if p.mobile == porte.nom]
    if isinstance(porte, Coulissante):
        ouvertes = [porte.deplacer(b) for b in siennes]
        return f"{porte.nom} {porte.mot}", lambda b: any(_croise(b, o, JEU) for o in ouvertes)
    la = [Obstacle(o.nom, o.x, o.y, o.z) for o in obstacles if o.quand in ("", quand)]
    angle = min(angle_libre(m, porte.nom, la), arret(m, porte.nom) or porte.angle)
    placee = Porte(porte.nom, porte.x + dx, porte.y + dy, porte.sens)
    ouvertes = [(placee.coins(b, angle), b[2]) for b in siennes]
    return f"{porte.nom} {porte.mot} à {angle}°", lambda b: any(
        min(z[1], b[2][1]) - max(z[0], b[2][0]) > JEU and _polygone_croise(coins, b[0], b[1], JEU) for coins, z in ouvertes)


def _butee(mob, siennes, obstacle, chez_soi=False):
    """`chez_soi` : l'obstacle est le meuble lui-même. Une vraie charnière écarte la porte du caisson en tournant, d'une
    façon propre à chaque modèle : l'axe fixe d'ici frôle la façade voisine (3 mm tolérés) et ne dit rien au-delà de 90°."""
    if isinstance(mob, Porte):
        return _butee_porte(mob, siennes, obstacle, 90, 0.3) if chez_soi else _butee_porte(mob, siennes, obstacle)
    return _butee_glisse(mob, siennes, lambda b: _croise(b, obstacle, JEU))


def angle_libre(m, nom, obstacles):
    """L'angle d'ouverture d'une porte avant de toucher un mur ou un voisin toujours présent."""
    porte = next(x for x in m.mobiles if x.nom == nom)
    dx, dy = m.position
    placee = Porte(nom, porte.x + dx, porte.y + dy, porte.sens, porte.angle)
    siennes = [b for p, b in _placees(m, m.planches) if p.mobile == nom]
    butees = (_butee_porte(placee, siennes, (o.x, o.y, o.z)) for o in obstacles if not o.quand)
    return min((b for b in butees if b is not None), default=porte.angle)


def arret(m, nom):
    """L'angle où sa butée arrête la porte ; None si elle n'en a pas ou ne la touche jamais."""
    porte = next(x for x in m.mobiles if x.nom == nom)
    siennes = [p.bornes for p in m.planches if p.mobile == nom]
    angles = [_butee_porte(porte, siennes, p.bornes) for p in m.planches if p.butee == nom]
    return min((a for a in angles if a is not None), default=None)


def _reste(porte, siennes, obstacles, angle):
    """(cm, nom) : la place qui reste entre la porte ouverte à `angle` et le voisin le plus proche, jusqu'à 10 cm."""
    for e in range(0, 101):
        for o in obstacles:
            if any(min(b[2][1], o.z[1]) > max(b[2][0], o.z[0]) and _polygone_croise(porte.coins(b, angle), o.x, o.y, -e / 10)
                   for b in siennes):
                return e / 10, o.nom
    return 10, ""


def _butee_posee(m, mob, siennes, obstacles):
    """Le contrôle d'une porte qui a sa butée : elle s'ouvre assez, s'arrête avant le mur, et la butée est loin de l'axe."""
    angle, murs = arret(m, mob.nom), [o for o in obstacles if not o.quand]
    if angle is None:
        return Alerte("verifier", f"{mob.nom} : ne touche jamais sa butée", "La butée est trop loin ou trop courte.")
    if angle < 90:
        return Alerte("bloquant", f"{mob.nom} : sa butée l'arrête à {angle}°", "Il faut 90° au moins pour vider le meuble.")
    dx, dy = m.position
    porte = next(x for x in m.mobiles if x.nom == mob.nom)
    x, y = (sum(sum(p.bornes[i]) / 2 for p in m.planches if p.butee == mob.nom)
            / sum(p.butee == mob.nom for p in m.planches) for i in (0, 1))
    largeur = max(math.dist((porte.x + dx, porte.y + dy), c) for b in siennes for c in mob.coins(b, 0))
    bras = math.dist((porte.x, porte.y), (x, y)) / largeur
    reste, nom = _reste(mob, siennes, murs, angle + PAS)   # l'angle est arrondi vers le bas : la place, au degré suivant
    contact = min((a for a in (_butee_porte(mob, siennes, (o.x, o.y, o.z)) for o in murs) if a is not None), default=None)
    sans = f" Sans elle, la porte toucherait vers {contact}°." if contact is not None else ""
    detail = f"Il reste {cote(reste)} cm avant : {nom or 'rien de proche'}.{sans} Appui à {bras * 100:.0f} % de la largeur de la porte."
    if reste < MARGE:
        return Alerte("verifier", f"{mob.nom} : sa butée l'arrête à {angle}°, trop près", detail)
    if bras < 0.5:
        return Alerte("verifier", f"{mob.nom} : butée trop près des charnières", detail + " Elle ferait levier : l'éloigner.")
    return Alerte("ok", f"{mob.nom} : sa butée l'arrête à {angle}°, avant : {nom or 'le mur'}", detail)


def _tampon_porte(m, mob, obstacles):
    """Le contrôle d'une porte arrêtée par un tampon qu'elle porte : il touche le voisin prévu avant tout le reste de la porte,
    et loin des charnières. Rend (angle d'arrêt ou None, alerte)."""
    placees = [(p.nom, b) for p, b in _placees(m, m.planches) if p.mobile == mob.nom]
    tampon, reste_porte = [b for n, b in placees if n == mob.tampon], [b for n, b in placees if n != mob.tampon]
    appuis = [o for o in obstacles if o.nom == mob.appui]
    touche = lambda bs: min((a for o in appuis if (a := _butee_porte(mob, bs, (o.x, o.y, o.z))) is not None), default=None)  # noqa: E731
    angle, sans = touche(tampon), touche(reste_porte)
    if angle is None:
        return None, Alerte("verifier", f"{mob.nom} : {mob.tampon} ne touche rien", f"Elle devait s'appuyer sur : {mob.appui}.")
    if sans is not None and sans < angle:
        return None, Alerte("verifier", f"{mob.nom} : touche avant sa butée, à {sans}°", f"Contre : {mob.appui}. Prendre une butée plus haute.")
    place, _ = _reste(mob, reste_porte, appuis, angle)
    largeur = max(math.dist((mob.x, mob.y), c) for b in reste_porte for c in mob.coins(b, 0))
    (x0, x1), (y0, y1), _ = tampon[0]
    bras = math.dist((mob.x, mob.y), ((x0 + x1) / 2, (y0 + y1) / 2)) / largeur
    detail = (f"Il reste {cote(place)} cm entre le reste de la porte et : {mob.appui}. Appui à {bras * 100:.0f} % de la largeur de la "
              "porte, compté depuis les charnières.")
    if place < MARGE / 2:                            # le caoutchouc s'écrase : un demi-centimètre au moins
        return angle, Alerte("verifier", f"{mob.nom} : sa butée ne dépasse pas assez", detail + " Prendre une butée plus haute.")
    if bras < 0.5:
        return angle, Alerte("verifier", f"{mob.nom} : butée trop près des charnières", detail + " Elle ferait levier : l'éloigner.")
    return angle, Alerte("ok", f"{mob.nom} : sa butée l'arrête à {angle}°, contre : {mob.appui}", detail)


def conflits(m):
    """Paires (a, b) : a ne s'ouvre pas en entier quand b est déjà ouvert, ou l'inverse. Un tiroir et la porte qui le cache
    n'en sont pas une : la porte s'ouvre d'abord, `ouvertures` regarde ce qu'elle laisse."""
    par = {x.nom: [b for p in m.planches if p.mobile == x.nom for b in p.boites] for x in m.mobiles}
    sortie = []
    for i, a in enumerate(m.mobiles):
        for b in m.mobiles[i + 1:]:
            if b.nom == getattr(a, "derriere", "") or a.nom == getattr(b, "derriere", ""):
                continue
            if any(_butee(a, par[a.nom], b.deplacer(x), True) is not None for x in par[b.nom]) or \
               any(_butee(b, par[b.nom], a.deplacer(x), True) is not None for x in par[a.nom]):
                sortie.append((a.nom, b.nom))
    return sortie


def ouvertures(m, obstacles):
    """Chaque porte et chaque tiroir contre le reste du meuble, les murs et les meubles voisins."""
    if not m.mobiles:
        return []
    sortie = []
    placees = _placees(m, m.planches)
    dx, dy = m.position
    gene = False
    selon = {}                                       # (disposition, voisin) : ce qu'il empêche d'ouvrir en entier
    for mob in m.mobiles:
        siennes = [b for p, b in placees if p.mobile == mob.nom]
        if isinstance(mob, Porte):
            mob = replace(mob, x=mob.x + dx, y=mob.y + dy)
        voulu = None
        if getattr(mob, "tampon", ""):
            voulu, alerte = _tampon_porte(m, mob, obstacles)
            sortie.append(alerte)
        if any(p.butee == mob.nom for p in m.planches):
            sortie.append(_butee_posee(m, mob, siennes, obstacles))
            mob = Porte(mob.nom, mob.x, mob.y, mob.sens, arret(m, mob.nom) or mob.angle)
        devant = getattr(mob, "derriere", "")
        autres = [Obstacle(p.nom, *b) for p, b in placees if mob.nom not in (p.mobile, p.butee) and not (devant and p.mobile == devant)]
        butees = {}
        for i, o in enumerate(autres + list(obstacles)):
            jusque = _butee(mob, siennes, (o.x, o.y, o.z), i < len(autres))
            if jusque is not None and jusque < butees.get(o.quand, (math.inf,))[0]:
                butees[o.quand] = (jusque, o.nom)
        for quand in dict.fromkeys([""] + [o.quand for o in obstacles]) if devant else ():
            nom, touche = _porte_devant(m, mob, obstacles, quand)
            jusque = _butee_glisse(mob, siennes, touche)
            if jusque is not None and jusque < min(butees.get(k, (math.inf,))[0] for k in ("", quand)):
                butees[quand] = (jusque, nom)
        if voulu is not None:                        # l'appui de la butée est voulu ; le mur d'après n'est jamais atteint
            selons = {o.quand for o in obstacles if o.quand}
            if "" in butees and selons and all(k in butees and butees[k][0] <= butees[""][0] for k in selons):
                del butees[""]
            butees = {k: v for k, v in butees.items() if v != (voulu, mob.appui)}
        for quand, (jusque, nom) in butees.items():
            gene = True
            porte = isinstance(mob, Porte)
            unite = f"{jusque}°" if porte else f"{cote(jusque)} cm sur {cote(abs(mob.course))}"
            if quand:
                selon.setdefault((quand, nom), []).append(f"{mob.nom} à {unite}")
                continue
            if porte and jusque >= 90:
                niveau, suite = "verifier", f"La charnière va à {cote(mob.angle)}° : prévoir une butée, ou une charnière à 95°."
            else:
                niveau, suite = "bloquant", ("Il faut 90° au moins pour vider le meuble." if porte else
                                             "Il ne sort pas en entier." if isinstance(mob, Tiroir) else "Elle ne s'ouvre pas en entier.")
            sortie.append(Alerte(niveau, f"{mob.nom} : s'arrête à {unite}, contre : {nom}", suite))
    sortie += [Alerte("conseil", f"{quand.capitalize()} : {nom} gêne l'ouverture", f"S'arrêtent : {_liste(quoi, 9)}.")
               for (quand, nom), quoi in selon.items()]
    if not gene:
        sortie.append(Alerte("ok", "Portes et tiroirs s'ouvrent en entier", "Un par un, contre les murs et les voisins."))
    paires = conflits(m)
    if paires:
        portes = [a for paire in paires for a in paire if any(x.nom == a and not isinstance(x, Tiroir) for x in m.mobiles)]
        tiroirs = [a for paire in paires for a in paire if any(x.nom == a and isinstance(x, Tiroir) for x in m.mobiles)]
        sortie.append(Alerte("conseil", "Ouvrir l'un après l'autre",
                             f"{_liste(portes)} ouverte{'s' if len(set(portes)) > 1 else ''} et {_liste(tiroirs)} sorti"
                             f"{'s' if len(set(tiroirs)) > 1 else ''} se gênent." if tiroirs else
                             "Se gênent : " + _liste(f"{a} et {b}" for a, b in paires) + "."))
    return sortie


# ------------------------------------------------------------------ flèche
def fleche(m, p, kg):
    """(flèche immédiate, flèche finale) en cm d'une planche posée sur ses deux bouts, charge répartie :
    5 q L⁴ / (384 E I), puis × (1 + kdef) pour le fluage (Eurocode 5, charge laissée à demeure)."""
    lg, lr, ep = (10 * v for v in p.dims)                             # mm
    mat = PHYSIQUE[m.panneaux[m.cle_panneau(p)]["matiere"]]
    inst = 5 * (kg * 9.81 / lg) * lg ** 4 / (384 * mat["E"] * lr * ep ** 3 / 12) / 10
    return inst, inst * (1 + mat["kdef"])


def fleche_appuis(raideur, q, lg, portee):
    """[(flèche en mm, longueur de référence en mm, où)] d'une planche de `lg` mm sur des appuis tous les `portee` mm,
    centrés sur elle : au milieu des travées, puis au bout qui dépasse. `raideur` : E I (N mm²) ; `q` : N/mm. Chaque
    travée et chaque bout est chargé seul (équation des trois moments), et seules les charges qui font descendre le point
    s'ajoutent : le pire chargement partiel. Un bout se juge sur deux fois sa longueur (porte-à-faux, Eurocode 5, 7.2)."""
    n = max(1, int(lg / portee + 1e-6))
    a = max(0.0, (lg - n * portee) / 2)
    milieu, bout = [0.0] * n, 0.0
    for charge in range(-1, n + 1):                          # -1 et n : les deux bouts ; sinon une travée
        mo = [0.0] * (n + 1)                                 # moments sur appuis, positifs vers le bas
        if charge in (-1, n):
            mo[max(charge, 0)] = -q * a * a / 2
        second = [-q * portee ** 2 / 4 * (charge in (i - 1, i)) for i in range(n + 1)]
        for _ in range(60):                                  # converge vite : la diagonale vaut quatre fois ses voisines
            for i in range(1, n):
                mo[i] = (second[i] - mo[i - 1] - mo[i + 1]) / 4
        for i in range(n):
            propre = 5 * q * portee ** 4 / 384 if charge == i else 0
            milieu[i] += max(0, propre + (mo[i] + mo[i + 1]) * portee ** 2 / 16) / raideur
        pente = (q * portee ** 3 / 24 if charge == 0 else 0) + mo[0] * portee / 3 + mo[1] * portee / 6
        bout += max(0, (q * a ** 4 / 8 if charge == -1 else 0) - pente * a) / raideur
    return [(max(milieu), portee, "entre deux appuis")] + ([(bout, 2 * a, "au bout qui dépasse")] if a else [])


def _fleche_charge(m, p, charge):
    """(immédiate, finale, longueur de référence, où), en cm : le point qui fléchit le plus pour sa longueur."""
    lg = p.dims[0]
    if not charge.portee or lg <= charge.portee:
        return *fleche(m, p, charge.kg), lg, ""
    mat = PHYSIQUE[m.panneaux[m.cle_panneau(p)]["matiere"]]
    raideur = mat["E"] * (10 * p.dims[1]) * (10 * p.dims[2]) ** 3 / 12
    inst, ref, ou = max(fleche_appuis(raideur, charge.kg * 9.81 / (10 * charge.portee), 10 * lg, 10 * charge.portee),
                        key=lambda t: t[0] / t[1])
    return inst / 10, inst / 10 * (1 + mat["kdef"]), ref / 10, ou


def fleches(m):
    sortie = []
    for charge in m.charges:
        lot = [p for p in m.planches if p.piece == charge.piece and p.panneau]
        if not lot:
            continue
        p = max(lot, key=lambda p: (lambda t: t[1] / t[2])(_fleche_charge(m, p, charge)))
        inst, fin, lg, ou = _fleche_charge(m, p, charge)
        mat = PHYSIQUE[m.panneaux[m.cle_panneau(p)]["matiere"]]
        if fin > lg / 150:
            niveau = "bloquant"
        elif fin > lg / 300:
            niveau = "verifier"
        else:
            niveau = "conseil" if inst > lg / 600 else "ok"
        suite = {"bloquant": "Trop souple : raccourcir, épaissir ou ajouter un appui.",
                 "verifier": "Limite : à éprouver avec la vraie charge.",
                 "conseil": "Solide, mais le creux se verra.", "ok": "Invisible à l'œil."}[niveau]
        appuis = f", appuis tous les {cote(charge.portee)}, au pire {ou}" if ou else ""
        sortie.append(Alerte(niveau, f"{charge.piece} : fléchit de {cote(fin * 10, 2 if ou and fin < 0.05 else None)} mm sous {cote(charge.kg)} kg"
                             + (" par travée" if ou else ""),
                             f"Portée de {cote(lg)}{appuis}, soit l/{lg / fin:.0f} après des années ({cote(inst * 10)} mm le premier jour). "
                             f"{suite} Charge supposée : {charge.source}.",
                             (mat["source"], _EC5, _SAG) + (((charge.source, charge.url),) if charge.url else ())))
    return sortie


# ------------------------------------------------------------------ cotes
def cotes_supposees(m):
    critiques = [c for c in m.cotes if c.critique]
    sortie = [Alerte("verifier", f"{c.nom} : {cote_juste(c.valeur)}, supposé",
                     c.detail, (("fiche", c.url),) if c.url else ()) for c in critiques if c.origine == "supposée"]
    if critiques and not sortie:
        sortie.append(Alerte("ok", "Les cotes critiques sont mesurées ou tirées d'une fiche", f"{len(critiques)} cotes."))
    return sortie


def controler(m, obstacles=(), ch=None):
    """Toutes les alertes, les plus graves d'abord."""
    ch = ch or chiffrage(m)
    alertes = (panneaux(m, ch) + volumes(m, obstacles) + ouvertures(m, obstacles) + fleches(m) + cotes_supposees(m))
    return sorted(alertes, key=lambda a: list(NIVEAUX).index(a.niveau))
