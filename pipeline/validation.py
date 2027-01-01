"""Règles de validation des données avant publication.

- Erreur : la publication est bloquée (le site garde la dernière version valide).
- Avertissement : publié quand même, mais signalé dans le rapport.
"""

import os
import re
import unicodedata
from collections import defaultdict

MAX_FILLOTS = 3


def cle_nom(prenom, nom):
    """Même normalisation que la colonne `cle` de Grist (outils/installer_import_rentree.py)."""
    s = re.sub(r"[\s\-–—'’_()]+", " ", f"{prenom} {nom}").lower()
    s = s.replace("œ", "oe").replace("æ", "ae")  # non décomposés par NFKD : ils disparaîtraient
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


def est_inconnu(p):
    return p["prenom"] == "?"


def noms_masques():
    """Dans GitHub Actions, le rapport est public : on n'y écrit que les numéros de ligne Grist."""
    return os.environ.get("GITHUB_ACTIONS") == "true"


def promo_affichee(promo):
    """Une promo non reconnue est un texte libre (un nom, si un collage est décalé d'une colonne) :
    on ne le recopie pas dans le rapport public."""
    return "non reconnue" if noms_masques() and not isinstance(promo, int) else promo


def libelle(p):
    if noms_masques():
        return f"promo {promo_affichee(p['promo'])} [ligne {p['id']}]"
    return " ".join(x for x in (p["prenom"], p["nom"]) if x) + f" ({p['promo']})" + f" [ligne {p['id']}]"


def valider(promos, personnes):
    erreurs, avertissements = [], []

    # --- Promos ---
    annees = {}
    for pr in promos:
        # Une ligne vide ajoutée par mégarde dans Promos arrive avec la promo 0.
        if not isinstance(pr["promo"], int) or not 1900 <= pr["promo"] <= 2100:
            erreurs.append(f"Promo invalide (doit être une année entière) : {promo_affichee(pr['promo'])!r} [ligne {pr['id']}]")
        elif pr["promo"] in annees:
            erreurs.append(f"Promo en double : {pr['promo']}")
        else:
            annees[pr["promo"]] = pr["nom"]
        if not pr["nom"]:
            avertissements.append(f"Promo {promo_affichee(pr['promo'])} sans nom [ligne {pr['id']}]")

    # --- Personnes ---
    if not personnes:
        erreurs.append("Aucune personne dans la table Personnes")
    par_id = {p["id"]: p for p in personnes}
    fillots = defaultdict(list)
    vus = {}

    for p in personnes:
        if not p["prenom"] and not p["nom"]:
            erreurs.append(f"Ligne {p['id']} sans prénom ni nom")
            continue
        if not p["prenom"] or not p["nom"]:
            avertissements.append(f"Nom incomplet : {libelle(p)}")
        if p["promo"] not in annees:
            erreurs.append(f"Promo inconnue ({promo_affichee(p['promo'])!r}) : {libelle(p)}")

        if not est_inconnu(p):
            cle = (p["promo"], cle_nom(p["prenom"], p["nom"]))
            if cle in vus:
                erreurs.append(f"Doublon : {libelle(p)} et {libelle(vus[cle])}")
            vus[cle] = p

        parrain = p["parrain"]
        if parrain is None:
            continue
        if not isinstance(parrain, int) or parrain not in par_id:
            valeur = "" if noms_masques() else f" ({parrain!r})"
            erreurs.append(f"Parrain non reconnu{valeur} : {libelle(p)}")
            continue
        if parrain == p["id"]:
            erreurs.append(f"Est son propre parrain : {libelle(p)}")
            continue
        fillots[parrain].append(p)
        pa = par_id[parrain]
        if isinstance(pa["promo"], int) and isinstance(p["promo"], int):
            ecart = p["promo"] - pa["promo"]
            if ecart <= 0:
                erreurs.append(f"Parrain pas plus ancien que son fillot : {libelle(pa)} -> {libelle(p)}")
            elif ecart != 1 and not (ecart == 2 and pa.get("redoublant")):
                avertissements.append(f"Écart de {ecart} ans entre parrain et fillot : {libelle(pa)} -> {libelle(p)}")

    # --- Cycles (A parrain de B parrain de ... A) ---
    etat = {}  # id -> "en cours" | "fini"
    for depart in par_id:
        chemin = []
        courant = depart
        while courant is not None and etat.get(courant) is None:
            etat[courant] = "en cours"
            chemin.append(courant)
            suivant = par_id[courant]["parrain"]
            courant = suivant if isinstance(suivant, int) and suivant in par_id and suivant != courant else None
        if courant is not None and etat.get(courant) == "en cours":
            boucle = chemin[chemin.index(courant):]
            erreurs.append("Cycle : " + " -> ".join(libelle(par_id[i]) for i in boucle))
        for i in chemin:
            etat[i] = "fini"

    # --- Avertissements de structure ---
    for pid, fs in fillots.items():
        if len(fs) > MAX_FILLOTS:
            avertissements.append(f"{len(fs)} fillots pour {libelle(par_id[pid])}")
    # Dans la dernière promo, personne n'a encore de fillot : un fillot sans parrain y est
    # isolé par construction, on le résume en une ligne au lieu de les lister.
    derniere = max(annees, default=None)
    nouveaux_sans_parrain = 0
    for p in personnes:
        if p["parrain"] is None and p["id"] not in fillots and not est_inconnu(p):
            if p["promo"] == derniere:
                nouveaux_sans_parrain += 1
            else:
                avertissements.append(f"Personne isolée (ni parrain ni fillot) : {libelle(p)}")
    if nouveaux_sans_parrain:
        avertissements.append(f"{nouveaux_sans_parrain} personne(s) de la promo {derniere} sans parrain")

    return erreurs, avertissements
