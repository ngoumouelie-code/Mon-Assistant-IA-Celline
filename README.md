# Celline - Assistant vocal personnel local

Celline est un assistant vocal Python local qui comprend des commandes en français, gère les fichiers et apprend les préférences de l'utilisateur avec SQLite.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Sur Linux/macOS, active l'environnement avec `source .venv/bin/activate`.

> Note Windows: si `pyaudio` échoue, installe une roue compatible ou utilise `pipwin install pyaudio`.

## Fonctionnalités

- Activation par mot éveil: `Dis assistant`
- Création, déplacement, copie, renommage, recherche et ouverture de fichiers
- Lecture et écriture de fichiers texte
- Suppression sécurisée via corbeille avec confirmation vocale
- Organisation d'un dossier par types: images, docs, archives, autres
- Journalisation dans `assistant.log`
- Apprentissage local dans `data/learning.db`
- Alias personnalisés: synonymes et chemins préférés
- Mémorisation des succès, échecs et corrections

## Configuration

Modifie `config.json`:

- `wake_word`: mot éveil
- `default_root`: racine autorisée par défaut (`~` pour le dossier utilisateur)
- `stt_engine`: `speech_recognition` ou `whisper`
- `voice_name`: nom partiel d'une voix installée
- `database_path`: chemin SQLite

## Exemples vocaux

- `Dis assistant, crée un dossier nommé Factures sur le Bureau`
- `Dis assistant, déplace le fichier rapport.pdf dans Documents`
- `Dis assistant, copie toutes les images de Téléchargements dans Images/2024`
- `Dis assistant, renomme notes.txt en notes_anciennes.txt`
- `Dis assistant, supprime le fichier temp.log`
- `Dis assistant, recherche tous les fichiers invoice dans Documents`
- `Dis assistant, ouvre le fichier config.json`
- `Dis assistant, lis le contenu du fichier journal.txt`
- `Dis assistant, organise le dossier Téléchargements par type`

## Apprentissage

Exécute l'exemple:

```powershell
python learning_example.py
```

Exemples de mémoire:

- `range` devient `organise`
- `travail` pointe vers un chemin préféré
- les commandes réussies et échouées alimentent `command_success`

Les données sont stockées localement dans `data/learning.db`.
