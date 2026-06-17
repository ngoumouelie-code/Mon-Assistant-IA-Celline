# Celline - Gestionnaire intelligent local

Celline est un gestionnaire intelligent en Python avec interface CustomTkinter. Il se pilote principalement au clavier, comprend des commandes en français, gère les fichiers, utilise Gemini/Ollama pour mieux interpréter les demandes et mémorise les préférences dans SQLite.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Sur macOS/Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Fonctionnalités

- Interface sombre : guide de commandes, chat/résultats, saisie clavier large, heure.
- Mode clavier par défaut pour éviter les problèmes de micro.
- Voix optionnelle via `voice_enabled` et `tts_enabled`.
- Gestion de fichiers : créer, lister, analyser, déplacer, copier, renommer, supprimer, rechercher, ouvrir, lire, écrire, organiser par type.
- Mémoire intelligente : alias, chemins préférés, statistiques, oubli d’alias/chemins.
- Informations ordinateur : système, disque, mémoire, CPU, batterie, réseau/IP.
- Compréhension IA : Gemini en priorité, Ollama en fallback.
- Sécurité : suppression vers la corbeille avec confirmation, logs dans `assistant.log`.

## Configuration

Dans `config.json` :

- `voice_enabled` : active l’écoute micro, par défaut `false`.
- `tts_enabled` : active la synthèse vocale, par défaut `false`.
- `database_path` : base SQLite, par défaut `learning.db`.
- `confirm_deletion` : confirmation avant suppression.
- `ai_planner.provider` : `gemini`.
- `ai_planner.fallback_provider` : `ollama`.
- `ai_planner.gemini_api_key_env` : variable attendue, par défaut `GEMINI_API_KEY`.

## Gemini

Crée `.env.local` depuis l’exemple, puis renseigne `GEMINI_API_KEY`.

```powershell
copy .env.local.example .env.local
```

Ne mets jamais la clé API dans `config.json` ni dans Git.

## Ollama

```powershell
ollama pull llama3.2
ollama serve
```

Celline utilise Gemini/Ollama uniquement pour produire une action JSON autorisée. Les fichiers sont toujours manipulés localement par `FileManager`.

## Commandes utiles

- `aide`
- `liste le dossier téléchargements`
- `analyse le dossier documents`
- `crée un dossier test dans documents`
- `crée un fichier notes.txt dans documents`
- `écris rendez-vous demain dans notes.txt`
- `déplace rapport.pdf dans mes documents`
- `copie image.png dans mes images`
- `renomme notes.txt en archive.txt`
- `supprime archive.txt`, puis `oui` ou `non`
- `recherche rapport dans documents`
- `ouvre config.json`
- `lis le contenu du fichier notes.txt`
- `organise le dossier téléchargements par type`
- `affiche ma mémoire`
- `liste alias`
- `liste chemins préférés`
- `statistiques`
- `oublie alias range`
- `donne-moi les infos de mon ordinateur`
- `combien de mémoire reste-t-il`
- `quel est l’espace disque libre`
- `donne mon adresse IP`
- `état de la batterie`
- `arrête-toi`

## Apprentissage

```powershell
python learning_example.py
```

Exemples :

- `apprends que range veut dire organise`
- `mémorise le chemin C:\Work comme mon boulot`
- `crée un dossier clients dans mon boulot`

Les données restent locales dans `learning.db`.

## Git et GitHub

Initialiser le dépôt si besoin :

```powershell
git init
git add .
git commit -m "Initial commit - structure pro + README"
```

Vérifier l’état du dépôt :

```powershell
git status
git log --oneline -5
```

Lier un dépôt GitHub distant, seulement après avoir créé le dépôt sur GitHub :

```powershell
git remote add origin <url>
git branch -M main
git push -u origin main
```

Avant chaque commit :

```powershell
git status
git diff
git add .
git commit -m "Description courte des modifications"
```

Ne commit jamais :

- `.env.local`
- `assistant.log`
- `.venv/`
- `learning.db` si tu ne veux pas partager ta mémoire locale
