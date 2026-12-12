import os

import streamlit as st

st.title("🧰 Boîte à outils")
st.caption("Petits utilitaires locaux pour gérer fichiers, médias et catalogues.")

st.markdown(
    """
Sélectionne un outil dans la barre latérale. Tous travaillent **sur tes dossiers locaux**.

| Catégorie | Outils |
|---|---|
| 🎵 **Audio** | Normaliser des FLAC · Extraire l'audio d'une vidéo · Renommer depuis les tags |
| 🖼️ **Images** | Redimensionner / compresser · Convertir (dont HEIC) · Trouver les doublons · Renuméroter |
| 🎬 **Vidéo** | Fusionner · Découper · Compresser |
| 📄 **PDF** | Extraire des pages · Fusionner · Supprimer / pivoter · Images ↔ PDF |
| 📁 **Fichiers** | Nettoyer les noms · Renommer en masse · Doublons · Arborescence → Excel |
| 🔤 **Données** | Convertir CSV ↔ Excel ↔ JSON |
| 📚 **Biblio** | Trier des cotes |
"""
)

# BAO_AIDE_CHEMINS : exemples de chemins propres à la machine (ex. dans un conteneur : dossiers montés).
EXEMPLES = os.getenv("BAO_AIDE_CHEMINS", "`M:/musiques` ou `C:/Users/.../doc.pdf`")
st.info(
    "Les chemins se saisissent en collant le chemin complet du dossier ou du fichier "
    f"(ex. {EXEMPLES}).",
    icon="💡",
)
