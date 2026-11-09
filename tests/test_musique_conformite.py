from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from tools import musique_conformite as mc


def test_piste_conformite_duree_formatee():
    piste = mc.PisteConformite(
        chemin=Path("test.flac"),
        nom="test.flac",
        duree=195.4,
        est_courte=False,
        valide=True,
    )
    assert piste.duree_formatee == "03:15"


def test_piste_conformite_invalide():
    piste = mc.PisteConformite(
        chemin=Path("corrupt.flac"),
        nom="corrupt.flac",
        duree=0.0,
        est_courte=True,
        valide=False,
        erreur="Corrompu",
    )
    assert "erreur" in piste.duree_formatee


@patch("tools.musique_conformite.mutagen")
def test_evaluer_piste_succes(mock_mutagen):
    mock_audio = MagicMock()
    mock_audio.info.length = 210.0
    mock_mutagen.File.return_value = mock_audio

    res = mc.evaluer_piste(Path("sample.flac"), seuil_secondes=35.0)
    assert res.valide is True
    assert res.duree == 210.0
    assert res.est_courte is False
    assert res.erreur is None


@patch("tools.musique_conformite.mutagen")
def test_evaluer_piste_courte(mock_mutagen):
    mock_audio = MagicMock()
    mock_audio.info.length = 29.8
    mock_mutagen.File.return_value = mock_audio

    res = mc.evaluer_piste(Path("preview.flac"), seuil_secondes=35.0)
    assert res.valide is True
    assert res.duree == 29.8
    assert res.est_courte is True


@patch("tools.musique_conformite.evaluer_piste")
def test_analyser_album_conforme(mock_eval, tmp_path):
    alb = tmp_path / "Artiste" / "Album1"
    alb.mkdir(parents=True)
    (alb / "01 - Track1.flac").touch()
    (alb / "02 - Track2.flac").touch()

    mock_eval.side_effect = [
        mc.PisteConformite(alb / "01 - Track1.flac", "01 - Track1.flac", 200.0, False, True),
        mc.PisteConformite(alb / "02 - Track2.flac", "02 - Track2.flac", 240.0, False, True),
    ]

    bilan = mc.analyser_album(alb, "Artiste")
    assert bilan is not None
    assert bilan.statut == "CONFORME"
    assert bilan.est_conforme is True
    assert bilan.nb_pistes == 2
    assert bilan.nb_courtes == 0


@patch("tools.musique_conformite.evaluer_piste")
def test_analyser_album_extraits_qobuz(mock_eval, tmp_path):
    alb = tmp_path / "Artiste" / "Album_Faux"
    alb.mkdir(parents=True)
    for i in range(1, 6):
        (alb / f"0{i} - Track.flac").touch()

    # Toutes les pistes font 30s
    mock_eval.side_effect = [
        mc.PisteConformite(alb / f"0{i} - Track.flac", f"0{i} - Track.flac", 30.0, True, True)
        for i in range(1, 6)
    ]

    bilan = mc.analyser_album(alb, "Artiste", seuil_secondes=35.0, seuil_ratio_extraits=0.70)
    assert bilan is not None
    assert bilan.statut == "EXTRAITS_30S"
    assert bilan.est_conforme is False
    assert bilan.nb_courtes == 5
    assert bilan.ratio_courtes == 1.0


@patch("tools.musique_conformite.evaluer_piste")
def test_analyser_album_a_verifier_interlude(mock_eval, tmp_path):
    alb = tmp_path / "Artiste" / "Album_Interlude"
    alb.mkdir(parents=True)
    for i in range(1, 6):
        (alb / f"0{i} - Track.flac").touch()

    # 1 seule piste fait 25s, les autres font 200s
    mock_eval.side_effect = [
        mc.PisteConformite(alb / "01 - Track.flac", "01 - Track.flac", 25.0, True, True),
        mc.PisteConformite(alb / "02 - Track.flac", "02 - Track.flac", 200.0, False, True),
        mc.PisteConformite(alb / "03 - Track.flac", "03 - Track.flac", 200.0, False, True),
        mc.PisteConformite(alb / "04 - Track.flac", "04 - Track.flac", 200.0, False, True),
        mc.PisteConformite(alb / "05 - Track.flac", "05 - Track.flac", 200.0, False, True),
    ]

    bilan = mc.analyser_album(alb, "Artiste", seuil_secondes=35.0, seuil_ratio_extraits=0.70)
    assert bilan is not None
    assert bilan.statut == "A_VERIFIER"
    assert bilan.nb_courtes == 1
    assert bilan.ratio_courtes == 0.20
