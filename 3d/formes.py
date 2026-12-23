# Les formes de commun/formes.py, dessinées dans Blender : la même description que la 3D des pages (commun/formes.js), donc les
# mêmes objets au même endroit. Cotes en cm, repère du modèle (y vers le sud) ; p (3d/rendu.py) convertit.
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def p(x, y, z):
    return Vector((x / 100, -y / 100, z / 100))


def _tour(axe, degres):
    """Un tour donné dans le repère du modèle, qui est le miroir de celui de Blender (y inversé)."""
    return Matrix.Rotation(math.radians(degres if axe == "y" else -degres), 4, axe.upper())


def _objet(sc, nom, sommets, faces, soude=False, vif=40):
    me = bpy.data.meshes.new(nom)
    me.from_pydata([tuple(s) for s in sommets], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    if soude:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(vif))
    o = bpy.data.objects.new(nom, me)
    sc.collection.objects.link(o)
    return o


def _boite(sc, nom, b, rayon=0.0):
    x0, x1, y0, y1, z0, z1 = b
    coins = [p(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    o = _objet(sc, nom, coins, [(0, 1, 2, 3), (4, 7, 6, 5), *((k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4))])
    if rayon:
        m = o.modifiers.new("arrondi", "BEVEL")
        m.width, m.segments, m.harden_normals = min(rayon, x1 - x0, y1 - y0, z1 - z0) / 100, 5, True
        o.data.shade_smooth()
    return o


def _anneaux(sc, nom, liste):
    n = len(liste[0])
    faces = [(a * n + k, a * n + (k + 1) % n, a * n + n + (k + 1) % n, a * n + n + k) for a in range(len(liste) - 1) for k in range(n)]
    bouts = [tuple(range(n)), tuple(range((len(liste) - 1) * n, len(liste) * n))]
    return _objet(sc, nom, [s for a in liste for s in a], faces + bouts, soude=True)


def _cercle(d, r, n=32):
    u = d.orthogonal().normalized()
    v = d.cross(u)
    return [u * r * math.cos(2 * math.pi * k / n) + v * r * math.sin(2 * math.pi * k / n) for k in range(n)]


def _tourne(sc, nom, c, profil):
    n = 72
    return _anneaux(sc, nom, [[p(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z)
                               for k in range(n)] for r, z in profil])


def _barre(sc, nom, d, a, rayons):
    bas, haut = p(*d), p(*a)
    axe = (haut - bas).normalized()
    return _anneaux(sc, nom, [[q + v for v in _cercle(axe, r / 100)] for q, r in ((bas, rayons[0]), (haut, rayons[1]))])


def _tube(sc, nom, points, r):
    q = [p(*x) for x in points]
    sens = [(b - a).normalized() for a, b in zip(q, q[1:])]
    bord = _cercle(sens[0], r / 100, 20)
    liste = [[q[0] + v for v in bord]]
    for i, d in enumerate(sens):
        if i + 1 < len(sens):
            n = (d + sens[i + 1]).normalized()
            bord = [v - d * (v.dot(n) / d.dot(n)) for v in bord]
        liste.append([q[i + 1] + v for v in bord])
        if i + 1 < len(sens):
            bord = [v - sens[i + 1] * v.dot(sens[i + 1]) for v in bord]
    return _anneaux(sc, nom, liste)


def _bande(sc, nom, ligne, bouts, e, axe):
    place = {"x": lambda u, v, w: p(w, u, v), "y": lambda u, v, w: p(u, w, v), "z": lambda u, v, w: p(u, v, w)}[axe]
    n, boucle, sommets = len(ligne), math.dist(ligne[0], ligne[-1]) < 1e-6, []
    for i, (u, v) in enumerate(ligne):
        a = ligne[i - 1] if i else ligne[-2] if boucle else ligne[0]
        b = ligne[i + 1] if i < n - 1 else ligne[1] if boucle else ligne[-1]
        lg = math.dist(a, b) or 1
        nu, nv = (b[1] - a[1]) / lg * e / 2, (a[0] - b[0]) / lg * e / 2
        sommets += [place(u + s * nu, v + s * nv, w) for s, w in ((-1, bouts[0]), (1, bouts[0]), (1, bouts[1]), (-1, bouts[1]))]
    faces = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(n - 1) for k in range(4)]
    return _objet(sc, nom, sommets, faces + ([] if boucle else [(0, 1, 2, 3), tuple(4 * n - 4 + k for k in range(4))]), soude=boucle)


def dessiner(sc, nom, f):
    """Une forme de commun/formes.py -> son objet Blender, sans matière."""
    genre = f["f"]
    if genre in ("boite", "coussin") and not f.get("g"):
        o = _boite(sc, nom, f["b"], f.get("r", 0))
        if "i" in f:
            axe, degres, *pivot = f["i"]
            c = Matrix.Translation(p(*pivot))
            o.data.transform(c @ _tour(axe, degres) @ c.inverted())
        return o
    if genre == "tour":
        return _tourne(sc, nom, f["c"], f["p"])
    if genre == "barre":
        return _barre(sc, nom, f["d"], f["a"], f["r"])
    if genre == "tube":
        return _tube(sc, nom, f["p"], f["r"])
    if genre == "bande":
        return _bande(sc, nom, f["p"], f["s"], f["e"], f["axe"])
    raise ValueError(f"forme non dessinée dans Blender : {genre}")


def poser(sc, nom, fichier, place):
    """Le modèle libre entier (gltf), à la place calculée par commun/formes.py sur sa version allégée."""
    avant = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=fichier)
    neufs = [o for o in sc.objects if o not in avant]
    racine = bpy.data.objects.new("pose_" + nom, None)
    sc.collection.objects.link(racine)
    for o in neufs:
        o.name = nom
        if o.parent is None:
            o.parent = racine
    m = Matrix.Identity(4)
    for axe, degres in place.get("r", ()):
        m = _tour(axe, degres) @ m
    racine.matrix_world = Matrix.Translation(p(*place["p"])) @ m @ Matrix.Scale(place["e"], 4)
    return neufs
