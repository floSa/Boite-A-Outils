"""Outil d'audit et de vérification de la conformité des albums musicaux avant transfert.

Détecte principalement les albums incomplets ou corrompus :
- Détection des « faux albums » composés d'extraits de 30 secondes (typiques des
  téléchargements Qobuz lors d'un échec d'authentification ou d'achat incomplet).
- Contrôle de la durée minimale et médiane des pistes audio.
- Détection des fichiers audio illisibles ou à l'en-tête corrompu.
- Possibilité d'isoler en quarantaine les albums non conformes pour éviter de
  polluer la bibliothèque du NAS.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

try:
    import mutagen
except ImportError:
    mutagen = None

EXT_AUDIO = (
    ".flac",
    ".mp3",
    ".m4a",
    ".wav",
    ".ogg",
    ".opus",
    ".wma",
    ".aac",
    ".aiff",
    ".alac",
)

Progression = Callable[[int, int], None]


@dataclass
class PisteConformite:
    """Informations de conformité d'une piste audio individuelle."""

    chemin: Path
    nom: str
    duree: float
    est_courte: bool
    valide: bool
    erreur: str | None = None

    @property
    def duree_formatee(self) -> str:
        """Formate la durée en mm:ss."""
        if not self.valide or self.duree <= 0:
            return "00:00 (erreur)"
        m = int(self.duree // 60)
        s = int(self.duree % 60)
        return f"{m:02d}:{s:02d}"


@dataclass
class AlbumConformite:
    """Bilan de conformité complet d'un dossier album."""

    artiste: str
    nom: str
    chemin: Path
    pistes: list[PisteConformite] = field(default_factory=list)
    nb_pistes: int = 0
    nb_courtes: int = 0
    nb_invalides: int = 0
    duree_totale: float = 0.0
    statut: str = "CONFORME"  # CONFORME, EXTRAITS_30S, CORROMPU, A_VERIFIER
    message: str = ""

    @property
    def est_conforme(self) -> bool:
        return self.statut == "CONFORME"

    @property
    def ratio_courtes(self) -> float:
        if self.nb_pistes == 0:
            return 0.0
        return self.nb_courtes / self.nb_pistes

    @property
    def duree_totale_formatee(self) -> str:
        h = int(self.duree_totale // 3600)
        m = int((self.duree_totale % 3600) // 60)
        s = int(self.duree_totale % 60)
        if h > 0:
            return f"{h}h {m:02d}m {s:02d}s"
        return f"{m:02d}m {s:02d}s"


def evaluer_piste(chemin: Path, seuil_secondes: float = 35.0) -> PisteConformite:
    """Analyse un fichier audio pour en extraire la durée exacte et valider son intégrité."""
    if mutagen is None:
        raise RuntimeError(
            "Le module 'mutagen' est requis pour mesurer la durée des fichiers audio."
        )

    try:
        audio = mutagen.File(str(chemin))
        if audio is None or audio.info is None:
            return PisteConformite(
                chemin=chemin,
                nom=chemin.name,
                duree=0.0,
                est_courte=True,
                valide=False,
                erreur="En-tête audio non reconnu ou corrompu",
            )

        duree = float(getattr(audio.info, "length", 0.0))
        if duree <= 0:
            return PisteConformite(
                chemin=chemin,
                nom=chemin.name,
                duree=0.0,
                est_courte=True,
                valide=False,
                erreur="Durée audio nulle ou indéterminée",
            )

        est_courte = duree <= seuil_secondes
        return PisteConformite(
            chemin=chemin,
            nom=chemin.name,
            duree=duree,
            est_courte=est_courte,
            valide=True,
            erreur=None,
        )

    except Exception as e:
        return PisteConformite(
            chemin=chemin,
            nom=chemin.name,
            duree=0.0,
            est_courte=True,
            valide=False,
            erreur=str(e),
        )


def analyser_album(
    album_dir: Path,
    artiste_nom: str = "",
    seuil_secondes: float = 35.0,
    seuil_ratio_extraits: float = 0.70,
) -> AlbumConformite | None:
    """Analyse l'ensemble des pistes d'un album pour évaluer sa conformité."""
    if not album_dir.is_dir():
        return None

    if not artiste_nom:
        artiste_nom = album_dir.parent.name

    fichiers_audio: list[Path] = []
    try:
        with os.scandir(album_dir) as it:
            for entry in it:
                if entry.name.startswith((".", "_")):
                    continue
                if entry.is_file():
                    ext = os.path.splitext(entry.name)[1].lower()
                    if ext in EXT_AUDIO:
                        fichiers_audio.append(Path(entry.path))
                elif entry.is_dir() and entry.name.lower().startswith(
                    ("cd", "disc", "disque")
                ):
                    # Multi-disques
                    with os.scandir(entry.path) as sub_it:
                        for sub_entry in sub_it:
                            if sub_entry.is_file():
                                sub_ext = os.path.splitext(sub_entry.name)[1].lower()
                                if sub_ext in EXT_AUDIO:
                                    fichiers_audio.append(Path(sub_entry.path))
    except OSError:
        return None

    if not fichiers_audio:
        return None

    fichiers_audio.sort(key=lambda p: p.name)
    pistes: list[PisteConformite] = [
        evaluer_piste(f, seuil_secondes=seuil_secondes) for f in fichiers_audio
    ]

    nb_pistes = len(pistes)
    nb_courtes = sum(1 for p in pistes if p.est_courte)
    nb_invalides = sum(1 for p in pistes if not p.valide)
    duree_totale = sum(p.duree for p in pistes if p.valide)

    ratio_courtes = nb_courtes / nb_pistes if nb_pistes > 0 else 0.0

    # Qualification du statut
    if nb_invalides > 0 and nb_invalides >= nb_pistes / 2:
        statut = "CORROMPU"
        message = f"{nb_invalides}/{nb_pistes} fichier(s) corrompu(s) ou illisible(s)."
    elif nb_pistes >= 2 and (
        ratio_courtes >= seuil_ratio_extraits or nb_courtes == nb_pistes
    ):
        statut = "EXTRAITS_30S"
        message = (
            f"Album d'extraits suspect : {nb_courtes}/{nb_pistes} pistes font <= {int(seuil_secondes)}s "
            f"({ratio_courtes*100:.0f}% de l'album)."
        )
    elif nb_pistes == 1 and nb_courtes == 1:
        statut = "EXTRAITS_30S"
        message = f"Single court suspect ({pistes[0].duree_formatee} <= {int(seuil_secondes)}s)."
    elif nb_courtes > 0:
        statut = "A_VERIFIER"
        message = f"{nb_courtes}/{nb_pistes} piste(s) courte(s) (probablement un interlude ou intro)."
    else:
        statut = "CONFORME"
        message = f"Album complet valide ({nb_pistes} pistes, {int(duree_totale // 60)} min)."

    return AlbumConformite(
        artiste=artiste_nom,
        nom=album_dir.name,
        chemin=album_dir,
        pistes=pistes,
        nb_pistes=nb_pistes,
        nb_courtes=nb_courtes,
        nb_invalides=nb_invalides,
        duree_totale=duree_totale,
        statut=statut,
        message=message,
    )


def scanner_conformite(
    racines: list[Path | str] | Path | str,
    *,
    progress: Progression | None = None,
    seuil_secondes: float = 35.0,
    seuil_ratio_extraits: float = 0.70,
) -> list[AlbumConformite]:
    """Scanne une ou plusieurs racines (format Artiste/Album) et évalue tous les albums."""
    if isinstance(racines, (str, Path)):
        liste_racines = [Path(racines)]
    else:
        liste_racines = [Path(r) for r in racines]

    # Collecter tous les dossiers d'albums
    albums_a_scanner: list[tuple[Path, str]] = []  # (chemin_album, nom_artiste)

    for racine in liste_racines:
        if not racine.is_dir():
            continue
        try:
            with os.scandir(racine) as it:
                for artiste_entry in it:
                    if artiste_entry.name.startswith(
                        (".", "_")
                    ) or not artiste_entry.is_dir():
                        continue
                    try:
                        with os.scandir(artiste_entry.path) as sub_it:
                            for album_entry in sub_it:
                                if album_entry.name.startswith(
                                    (".", "_")
                                ) or not album_entry.is_dir():
                                    continue
                                albums_a_scanner.append(
                                    (Path(album_entry.path), artiste_entry.name)
                                )
                    except OSError:
                        continue
        except OSError:
            continue

    total = len(albums_a_scanner)
    resultats: list[AlbumConformite] = []

    for idx, (alb_path, art_nom) in enumerate(albums_a_scanner, start=1):
        bilan = analyser_album(
            alb_path,
            artiste_nom=art_nom,
            seuil_secondes=seuil_secondes,
            seuil_ratio_extraits=seuil_ratio_extraits,
        )
        if bilan is not None:
            resultats.append(bilan)

        if progress:
            progress(idx, total)

    return resultats


def isoler_en_quarantaine(
    albums: list[AlbumConformite],
    dossier_quarantaine: Path | str,
) -> int:
    """Déplace les albums non conformes dans un dossier de quarantaine pour bloquer leur transfert."""
    cible_base = Path(dossier_quarantaine)
    cible_base.mkdir(parents=True, exist_ok=True)

    nb_deplaces = 0
    for alb in albums:
        if alb.est_conforme:
            continue
        dst = cible_base / alb.artiste / alb.nom
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(alb.chemin), str(dst))
            nb_deplaces += 1
        except OSError:
            continue

    return nb_deplaces
