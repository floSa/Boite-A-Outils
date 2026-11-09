# 📋 Consignes & Protocole Opératoire : Gestion de la Bibliothèque Musicale

Ce document détaille l'ensemble du protocole, des règles opérationnelles et des outils développés pour le traitement, la vérification de conformité, le transfert et la maintenance de la bibliothèque musicale personnelle.

---

## 1. Vue d'Ensemble de l'Architecture

### Emplacements clés
* **Dossiers de travail locaux (SSD `C:`) :**
  * `C:\Users\FLORIAN\Music\Deezy` : Téléchargements Deezer.
  * `C:\Users\FLORIAN\Music\__Albums` : Albums complets téléchargés.
  * `C:\Users\FLORIAN\Music\__QBDLX_Download` : Téléchargements Qobuz.
  * *Règle impérative :* Ces 3 dossiers racines ne doivent **jamais être supprimés**. Seuls leurs contenus internes sont vidés une fois les transferts validés, afin de libérer l'espace SSD tout en restant prêts pour de futurs ajouts.
* **Destination centrale (NAS DIY - Partage SMB) :**
  * `M:\musiques\__Autres` : Arborescence générale organisée en `Artiste / Album / Fichiers audio`.
  * `M:\musiques` : Racine globale contenant les autres catégories (`__B.O`, `__COMPILS`, `__JEUX`, etc.).
* **Catalogue de sortie :**
  * `C:\Users\FLORIAN\Desktop\Bibliotheque_AAAA_MM.xlsx` : Fichier Excel récapitulatif généré sur le Bureau.

---

## 2. Protocole Opératoire en 8 Étapes

Chaque lot de nouveaux fichiers doit suivre strictement cet ordre d'exécution :

```mermaid
flowchart TD
    A["1. Vérification Conformité & Intégrité (Règle des 30s)"] --> B["2. Uniformisation des Noms (clean_library)"]
    B --> C["3. Regroupement des Singles (musique)"]
    C --> D["4. Détection & Suppression des Doublons Locaux"]
    D --> E["5. Transfert Robocopy vers le NAS & Vidage C:"]
    E --> F["6. Maintenance Globale sur le NAS (M:)"]
    F --> G["7. Régénération du Catalogue Excel"]
    G --> H["8. Suivi Git (Commit & Push)"]
```

---

### Étape 1 : Vérification de la Conformité & Intégrité *(Nouvel Outil à Intégrer)*
* **Objectif :** Valider l'intégrité audio des pistes avant toute manipulation ou transfert.
* **Règle des 30 secondes (Détection des extraits Qobuz) :**
  * Lors d'achats ou téléchargements Qobuz mal authentifiés ou interrompus, des pistes de démonstration de 30 secondes peuvent être téléchargées par erreur à la place de l'album complet.
  * Si la majorité ($\ge 80\%$) ou la totalité des pistes d'un album dure $\le 30$ secondes, l'album est déclaré **non conforme / défectueux**.
  * Un tel album est mis en quarantaine ou bloqué pour empêcher sa copie sur le NAS.
* **Contrôles supplémentaires :**
  * Intégrité des en-têtes audio (FLAC, MP3, etc.).
  * Détection des fichiers corrompus ou illisibles à la lecture des métadonnées.

---

### Étape 2 : Uniformisation des Noms (`clean_library`)
* **Dossiers d'albums :**
  * Retrait des suffixes techniques de fin : `(Clean)`, `(Explicit)`, `[UPC...]`, `{WEB}`.
  * Retrait de l'année uniquement si elle précédait un suffixe dur (ex. `Nom (2023) (Clean) [UPC]` $\to$ `Nom`).
  * Préservation des mentions porteuses de sens : `(Deluxe)`, `(Bande Originale du Film)`.
* **Fichiers audio :**
  * Harmonisation au format : `01 - Titre.ext` (suppression de l'artiste en tête du fichier, découpage sur le premier ` - `).

---

### Étape 3 : Regroupement des Singles (`musique`)
* **Définition :** Tout dossier d'album ne contenant qu'une seule piste audio est classé comme *Single*.
* **Actions :**
  * Déplacement de la piste vers `<Artiste>/Singles/<Titre>.ext` (numéro de piste retiré s'il est préfixé).
  * Les fichiers annexes (`.cue`, `.lrc`, `.pdf`, `.nfo`) suivent le morceau.
  * Les images résiduelles et junk (`thumbs.db`, `.ds_store`) sont purgées, et le dossier album vidé est supprimé proprement (pas de dossier corbeille parasite sur les partages).

---

### Étape 4 : Détection & Suppression des Doublons Locaux (`musique_doublons`)
1. **Pistes audio clonées :** Même numéro ou même nom de titre avec suffixe de collision (ex. ` (2)`).
2. **Singles déjà en album :** Pistes isolées dans `Singles/` dont le titre existe déjà dans un album complet de l'artiste $\to$ suppression de la piste isolée.
3. Suppression directe et propre (sans corbeille encombrante).

---

### Étape 5 : Transfert Robocopy vers le NAS & Vidage Local (`musique_transferer`)
* **Commande Robocopy :**
  ```powershell
  robocopy "<Source>" "M:\musiques\__Autres" /S /COPY:DAT /DCOPY:DAT /R:2 /W:1 /NP
  ```
* **Contrôle d'intégrité :** Code retour $< 8$ (succès).
* **Vidage immédiat :** Purgation des fichiers et sous-dossiers locaux dans `Deezy`, `__Albums`, `__QBDLX_Download` tout en conservant les répertoires racines vides.

---

### Étape 6 : Maintenance Globale sur le NAS (`M:\musiques\__Autres`)
* Réexécution des passes de déduplication et de singles sur l'ensemble de la bibliothèque du NAS :
  * Fusion des singles avec la collection existante.
  * Élimination des pistes en double ajoutées par la fusion.
  * Traitement des versions albums Standard vs Deluxe si configuré.

---

### Étape 7 : Régénération du Catalogue de la Bibliothèque (`catalogue`)
* Scan en lecture seule de `M:\musiques` sur l'ensemble des catégories.
* Génération du classeur Excel structuré :
  * Colonnes : `Artiste`, `Album`.
  * Fichier : `C:\Users\FLORIAN\Desktop\Bibliotheque_AAAA_MM.xlsx`.

---

### Étape 8 : Suivi des Modifications & Git (Commit & Push)
* Validation des scripts et de la documentation.
* Commits réguliers au format conventionnel :
  * `feat:` Nouvelle fonctionnalité (ex. outil de conformité).
  * `fix:` Correction de bug.
  * `docs:` Mise à jour de la documentation.
  * `refactor:` Optimisation du code.
* Pousser sur le dépôt Git personnel distant (`origin/main`).

---

## 3. Lancement de la Boîte à Outils

L'application repose sur Python 3.12, `uv` et Streamlit.

### Démarrage rapide :
Dans le dossier du projet :
```bash
uv run streamlit run app.py
```
L'interface est accessible dans le navigateur web à l'adresse :
👉 `http://localhost:8501`

---

## 4. Politique de Gestion des Fichiers Logs & Nettoyage

* **Journaux d'annulation (`.undo_logs/`) :**
  * Emplacement : Centralisé sous l'application dans `.undo_logs/`.
  * Règle : Les fichiers `.undo.json` permettent d'annuler les opérations de renommage/singles. Les fichiers temporaires d'éditeurs `*.~1~` peuvent être purgés régulièrement.
* **Fichiers de logs à la racine de `C:\Users\FLORIAN\Music` :**
  * Les fichiers historiques `.log` (Robocopy d'août/septembre) sont obsolètes et peuvent être supprimés sans risque.
  * Le fichier `RAPPORT_AUDIT_DOUBLONS_NAS.md` recense les divergences d'artistes à corriger sur le NAS et mérite d'être conservé en référence.
