"""Page de suivi du projet (site/suivi.html) : choix à faire, avancement, vérifications, choix faits. Données : suivi.py."""
from dataclasses import dataclass
from html import escape


@dataclass(frozen=True)
class Choix:
    piece: str
    question: str
    lien: str
    contexte: str
    options: tuple[tuple[str, str], ...]     # (nom, ce que ça change)
    conseil: int | None = None               # rang de l'option conseillée


@dataclass(frozen=True)
class Etat:
    nom: str
    lien: str
    texte: str


@dataclass(frozen=True)
class Decide:
    date: str
    piece: str
    texte: str


@dataclass(frozen=True)
class Suivi:
    date: str
    choix: tuple[Choix, ...] = ()
    etats: tuple[Etat, ...] = ()
    verifier: tuple[tuple[str, str], ...] = ()
    decides: tuple[Decide, ...] = ()


def _choix(n: int, c: Choix) -> str:
    options = "".join(
        f'<li><b>{escape(nom)}{" (conseillé)" if i == c.conseil else ""}</b><small>{escape(texte)}</small></li>'
        for i, (nom, texte) in enumerate(c.options))
    return (f'<section class="choix-a-faire"><h3>{n}. {escape(c.piece)} : {escape(c.question)}</h3>'
            f'<p>{escape(c.contexte)} <a href="{escape(c.lien)}">Voir la page</a></p><ul class="liste">{options}</ul></section>')


def corps(s: Suivi) -> str:
    n = len(s.choix)
    chapo = "Aucun choix en attente" if not n else f"{n} choix en attente" if n > 1 else "Un choix en attente"
    blocs = [f'<p class="chapo">{chapo}. À jour au {escape(s.date)}, cotes en centimètres.</p>']
    if s.choix:
        blocs.append("<h2>Choix à faire</h2>" + "".join(_choix(i, c) for i, c in enumerate(s.choix, 1)))
    if s.etats:
        blocs.append('<h2>Où en est chaque pièce</h2><ul class="liste">' + "".join(
            f'<li><a href="{escape(e.lien)}"><b>{escape(e.nom)}</b></a><small>{escape(e.texte)}</small></li>' for e in s.etats) + "</ul>")
    if s.verifier:
        blocs.append('<h2>À vérifier sur place</h2><ul class="liste">' + "".join(
            f"<li><b>{escape(p)}</b><small>{escape(t)}</small></li>" for p, t in s.verifier) + "</ul>")
    if s.decides:
        blocs.append('<h2>Choix faits</h2><ul class="liste">' + "".join(
            f"<li><b>{escape(d.piece)}</b><small>{escape(d.texte)} {escape(d.date)}</small></li>" for d in s.decides) + "</ul>")
    return "".join(blocs)
