"""Allège un modèle 3D pour l'onglet 3D des pages. S'exécute dans Blender, par les recettes `just modeles-3d` et `just modeles-locaux` :

  blender -b --python outils/modele_3d.py -- <source.gltf|.glb> <sortie.json> <triangles> [<saturation> <valeur>]

Écrit des triangles sans texture, une couleur par sommet lue dans la texture : {b: boîte [x0, x1, y0, y1, z0, z1] en cm, p: points en
dixièmes de millimètre, t: triangles, c: couleurs de 0 à 255}. Repère des pages : x, y vers le sud, z vers le haut.
"""
import colorsys
import json
import sys

import bpy

source, sortie, triangles, *teinte = sys.argv[sys.argv.index("--") + 1:]
saturation, valeur = map(float, teinte or (1, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
objets = [o for o in bpy.context.scene.objects if o.type == "MESH"]
total = sum(len(p.vertices) - 2 for o in objets for p in o.data.polygons)
images = {}


def pixels(image):
    if image.name not in images:
        images[image.name] = (image.size[0], image.size[1], image.pixels[:], image.channels)
    return images[image.name]


def lineaire_vers_ecran(v):
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def couleur(matiere):
    """uv -> (r, v, b) d'écran de 0 à 1, depuis la texture de couleur ou la couleur unie."""
    bsdf = next(n for n in matiere.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    lien = next((l for l in matiere.node_tree.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    noeud = lien and lien.from_node
    while noeud and noeud.type != "TEX_IMAGE":
        amont = [l.from_node for e in noeud.inputs for l in e.links]
        noeud = next((n for n in amont if n.type == "TEX_IMAGE"), amont[0] if amont else None)
    if not noeud:
        unie = tuple(lineaire_vers_ecran(v) for v in bsdf.inputs["Base Color"].default_value[:3])
        return lambda uv: unie
    large, haut, px, n = pixels(noeud.image)

    def lire(uv):
        i = (int(uv[1] % 1 * (haut - 1)) * large + int(uv[0] % 1 * (large - 1))) * n
        return px[i:i + 3]
    return lire


points, faces, couleurs = [], [], []
for o in objets:
    bpy.context.view_layer.objects.active = o
    for m, reglage in (("WELD", dict(merge_threshold=1e-5)), ("DECIMATE", dict(ratio=min(1, int(triangles) / total))), ("TRIANGULATE", {})):
        mod = o.modifiers.new(m, m)
        for k, v in reglage.items():
            setattr(mod, k, v)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    maille, base = o.data, len(points)
    lectures = [couleur(m) for m in maille.materials]
    uvs = maille.uv_layers.active.data if maille.uv_layers.active else None
    sommes = [[0, 0, 0, 0] for _ in maille.vertices]
    for f in maille.polygons:
        for b, s in zip(f.loop_indices, f.vertices):
            for i, v in enumerate((*lectures[f.material_index](uvs[b].uv if uvs else (0, 0)), 1)):
                sommes[s][i] += v
    for v, (r, g, b, n) in zip(maille.vertices, sommes):
        p = o.matrix_world @ v.co
        points.append((p.x, -p.y, p.z))
        h, l, s = colorsys.rgb_to_hls(*(min(1, c / max(n, 1)) for c in (r, g, b)))
        couleurs += [round(255 * c) for c in colorsys.hls_to_rgb(h, l * valeur, s * saturation)]
    faces += [base + i for f in maille.polygons for i in f.vertices]
bornes = [round(f(p[i] for p in points) * 100, 2) for i in range(3) for f in (min, max)]
with open(sortie, "w", encoding="utf-8") as f:
    json.dump(dict(b=bornes, p=[round(v * 10000) for p in points for v in p], t=faces, c=couleurs), f, separators=(",", ":"))
print("écrit", sortie, len(faces) // 3, "triangles", bornes)
