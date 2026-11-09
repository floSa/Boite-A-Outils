# 📋 Consignes de Transfert de Musique (`transfert_de_musique.md`)

Ce document définit les consignes obligatoires à suivre avant, pendant et après chaque transfert de musique depuis le disque local `C:` vers le NAS.

---

## 1. Emplacements & Invariants

* **Dossiers sources locaux (SSD `C:`) :**
  * `C:\Users\FLORIAN\Music\Deezy`
  * `C:\Users\FLORIAN\Music\__Albums`
  * `C:\Users\FLORIAN\Music\__QBDLX_Download`
  * **Règle absolue :** Ces 3 dossiers racines ne doivent **jamais être supprimés**. Seul leur contenu est vidé après confirmation du transfert.
* **Destination (NAS) :**
  * `M:\musiques\__Autres` (structure standard `Artiste / Album / Titres`).
* **Catalogue de sortie :**
  * `C:\Users\FLORIAN\Desktop\Bibliotheque_AAAA_MM.xlsx`.

---

## 2. Ordre Strict d'Exécution du Transfert

Chaque lot de nouveaux fichiers doit suivre ces étapes dans l'ordre :

```mermaid
flowchart TD
    A["1. Vérification de la Conformité (Règle des 30s)"] --> B["2. Uniformisation des Noms (clean_library)"]
    B --> C["3. Regroupement des Singles (musique)"]
    C --> D["4. Détection & Suppression des Doublons Locaux"]
    D --> E["5. Transfert Robocopy vers le NAS & Vidage C:"]
    E --> F["6. Maintenance Globale sur le NAS (M:)"]
    F --> G["7. Régénération du Catalogue Excel sur le Bureau"]
```

---

### Étape 1 : Vérification de la Conformité des Albums *(Nouvel Outil)*
* **Règle des 30 secondes :**
  * Vérifier la durée des pistes audio via `mutagen`.
  * Si $\ge 70\%$ des pistes d'un album font $\le 35$ secondes (ou toutes les pistes), il s'agit d'un téléchargement Qobuz échoué (extraits de preview).
  * **Action :** Ces albums sont bloqués et isolés en quarantaine. Ils ne doivent **jamais** être transférés sur le NAS.
* **Intégrité audio :** Détecter et isoler tout fichier corrompu ou illisible.

---

### Étape 2 : Uniformisation des Noms (`clean_library`)
* Supprimer les suffixes parasites des dossiers d'albums : `(Clean)`, `(Explicit)`, `[UPC...]`, `{WEB}`.
* Harmoniser les noms des fichiers audio au format : `01 - Titre.ext` (retrait de l'artiste en tête de fichier).

---

### Étape 3 : Regroupement des Singles (`musique`)
* Tout dossier d'album ne contenant qu'une seule piste audio est un *Single*.
* Déplacer la piste vers `<Artiste>/Singles/<Titre>.ext` (numéro retiré).
* Les fichiers annexes (`.cue`, `.lrc`, `.pdf`, `.nfo`) suivent la piste.
* Les images et fichiers junk sont purgés, et le dossier album vidé est supprimé proprement.

---

### Étape 4 : Détection & Suppression des Doublons Locaux (`musique_doublons`)
* Supprimer les pistes clonées dans un même album.
* Supprimer les singles déjà inclus dans un album complet du même artiste.

---

### Étape 5 : Transfert Robocopy & Vidage de `C:` (`musique_transferer`)
* Exécuter la copie miroir Robocopy vers `M:\musiques\__Autres` :
  ```powershell
  robocopy "<Source>" "M:\musiques\__Autres" /S /COPY:DAT /DCOPY:DAT /R:2 /W:1 /NP
  ```
* Vérifier le code de succès ($< 8$).
* Vider intégralement les sous-dossiers et fichiers de `Deezy`, `__Albums` et `__QBDLX_Download` (les 3 dossiers racines restent vides à 0 octet).

---

### Étape 6 : Maintenance Globale sur le NAS (`M:\musiques\__Autres`)
* Passer l'uniformisation des noms, le regroupement des singles et la déduplication sur l'ensemble de la bibliothèque du NAS pour fusionner proprement les nouveaux ajouts.

---

### Étape 7 : Catalogue Excel
* Scanner `M:\musiques` et régénérer le fichier Excel à jour sur le Bureau (`C:\Users\FLORIAN\Desktop\Bibliotheque_AAAA_MM.xlsx`).
