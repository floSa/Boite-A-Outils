from pathlib import Path

import pandas as pd
import streamlit as st

from tools.musique_conformite import (
    AlbumConformite,
    isoler_en_quarantaine,
    scanner_conformite,
)
from ui import champ_dossier

st.title("🛡️ Vérifier la conformité des albums")
st.caption(
    "Contrôle l'intégrité et la durée des morceaux avant transfert vers le NAS. "
    "Détecte spécifiquement les **extraits de 30 secondes** (téléchargements Qobuz échoués) "
    "et les fichiers audio illisibles pour éviter de polluer la discothèque."
)

col_doss, col_opt = st.columns([2, 1])

with col_doss:
    dossier_racine = champ_dossier(
        "Dossier source à vérifier (ou racine contenant Artiste/Album)",
        "conformite_racine",
        valeur_defaut="C:/Users/FLORIAN/Music/__QBDLX_Download",
    )

with col_opt:
    seuil_sec = st.slider(
        "Seuil d'extrait court (secondes)",
        min_value=15,
        max_value=60,
        value=35,
        step=5,
        help="Les pistes dont la durée est inférieure ou égale à ce seuil sont considérées comme de courts extraits.",
    )
    ratio_suspect = st.slider(
        "Seuil d'alerte album suspect (%)",
        min_value=50,
        max_value=100,
        value=70,
        step=5,
        help="Proportion minimale de pistes courtes pour déclarer l'album non conforme.",
    )

st.markdown("---")

col_btn1, col_btn2 = st.columns([1, 3])
with col_btn1:
    lancer_scan = st.button("🔍 Analyser la conformité", type="primary", use_container_width=True)

if lancer_scan:
    if not dossier_racine or not Path(dossier_racine).is_dir():
        st.error(f"Dossier invalide ou introuvable : {dossier_racine}")
        st.stop()

    barre = st.progress(0.0, text="Analyse audio en cours...")

    def _prog(fait: int, total: int) -> None:
        pct = fait / total if total else 1.0
        barre.progress(pct, text=f"Analyse des albums : {fait}/{total}")

    resultats = scanner_conformite(
        dossier_racine,
        progress=_prog,
        seuil_secondes=float(seuil_sec),
        seuil_ratio_extraits=float(ratio_suspect) / 100.0,
    )
    barre.empty()
    st.session_state["conformite_resultats"] = resultats
    st.session_state["conformite_racine_analysee"] = dossier_racine

resultats: list[AlbumConformite] | None = st.session_state.get("conformite_resultats")

if resultats is not None:
    nb_total = len(resultats)
    extraits = [a for a in resultats if a.statut == "EXTRAITS_30S"]
    corrompus = [a for a in resultats if a.statut == "CORROMPU"]
    a_verifier = [a for a in resultats if a.statut == "A_VERIFIER"]
    conformes = [a for a in resultats if a.statut == "CONFORME"]

    # Métriques récapitulatives
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Albums conformes", len(conformes))
    m2.metric("Extraits ~30s (Qobuz)", len(extraits), delta=f"-{len(extraits)}" if extraits else None, delta_color="inverse")
    m3.metric("Fichiers corrompus", len(corrompus), delta=f"-{len(corrompus)}" if corrompus else None, delta_color="inverse")
    m4.metric("À vérifier (interludes)", len(a_verifier))

    st.markdown("### Détail de l'analyse")

    tab_extraits, tab_corrompus, tab_verif, tab_conformes = st.tabs([
        f"🚨 Extraits 30s ({len(extraits)})",
        f"⚠️ Corrompus ({len(corrompus)})",
        f"🔍 À vérifier ({len(a_verifier)})",
        f"✅ Conformes ({len(conformes)})",
    ])

    with tab_extraits:
        if extraits:
            st.error(
                f"**{len(extraits)} album(s) détecté(s) comme composés d'extraits !** "
                "Ces albums proviennent probablement d'un téléchargement Qobuz non authentifié."
            )
            data_extraits = [
                {
                    "Artiste": a.artiste,
                    "Album": a.nom,
                    "Pistes courtes": f"{a.nb_courtes}/{a.nb_pistes}",
                    "Ratio courtes": f"{a.ratio_courtes*100:.0f}%",
                    "Durée totale": a.duree_totale_formatee,
                    "Diagnostic": a.message,
                }
                for a in extraits
            ]
            st.dataframe(pd.DataFrame(data_extraits), use_container_width=True)

            # Option d'isolation
            dossier_quarantaine = st.text_input(
                "Dossier de quarantaine pour isoler ces faux albums :",
                value=str(Path(st.session_state["conformite_racine_analysee"]) / "_Quarantaine_Extraits_30s"),
            )
            if st.button("📦 Isoler les albums d'extraits vers la quarantaine", type="secondary"):
                nb_isoles = isoler_en_quarantaine(extraits, dossier_quarantaine)
                st.success(f"{nb_isoles} album(s) déplacé(s) vers {dossier_quarantaine} !")
                st.session_state.pop("conformite_resultats", None)
                st.rerun()
        else:
            st.success("Aucun album d'extraits suspects détecté. Tous les albums ont des morceaux complets !")

    with tab_corrompus:
        if corrompus:
            st.error(f"{len(corrompus)} album(s) avec des fichiers corrompus ou illisibles.")
            data_corrompus = [
                {
                    "Artiste": a.artiste,
                    "Album": a.nom,
                    "Fichiers invalides": f"{a.nb_invalides}/{a.nb_pistes}",
                    "Diagnostic": a.message,
                }
                for a in corrompus
            ]
            st.dataframe(pd.DataFrame(data_corrompus), use_container_width=True)
        else:
            st.success("Aucun fichier audio corrompu ou illisible.")

    with tab_verif:
        if a_verifier:
            st.info(
                f"{len(a_verifier)} album(s) comportent 1 ou 2 pistes courtes (ex: intro, outro ou interlude), "
                "mais le reste de l'album est de durée normale."
            )
            data_verif = [
                {
                    "Artiste": a.artiste,
                    "Album": a.nom,
                    "Pistes courtes": f"{a.nb_courtes}/{a.nb_pistes}",
                    "Durée totale": a.duree_totale_formatee,
                    "Diagnostic": a.message,
                }
                for a in a_verifier
            ]
            st.dataframe(pd.DataFrame(data_verif), use_container_width=True)
        else:
            st.write("Aucun album en statut intermédiaire.")

    with tab_conformes:
        if conformes:
            st.success(f"{len(conformes)} album(s) 100% conforme(s) et prêts au transfert !")
            data_conformes = [
                {
                    "Artiste": a.artiste,
                    "Album": a.nom,
                    "Pistes": a.nb_pistes,
                    "Durée totale": a.duree_totale_formatee,
                }
                for a in conformes
            ]
            st.dataframe(pd.DataFrame(data_conformes), use_container_width=True)
