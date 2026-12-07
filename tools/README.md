# tools/ : scripts à lancer sur le PC de l'auteur

## `appeler_mistral.py` (mécanisme 7)

Envoie les consignes du mécanisme 7 au modèle Ministral 3 8B et écrit les réponses à côté.
Il n'utilise que Python de base, et tourne sur le PC de l'auteur.

### Mode retenu : en local avec llama.cpp (07/12/2026)

L'API de Mistral a été abandonnée : le compte gratuit répondait « aucun budget API
configuré » (erreur 402). Le modèle tourne donc sur le PC : rien ne sort de la machine,
et il n'y a ni clé ni compte.

```powershell
winget install llama.cpp
llama-server -hf mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M --port 8080
```

Dans une autre fenêtre PowerShell, depuis le dépôt :

```powershell
git pull
python tools/appeler_mistral.py --local --test
python tools/appeler_mistral.py --local results/documentation/conception/consignes.jsonl
git add results/documentation
git commit -m "Mécanisme 7 : réponses du modèle local (conception)"
git push
```

Le serveur n'écoute que sur le PC (127.0.0.1) : ne pas ajouter `--host 0.0.0.0`.

### Ancien mode : l'API de Mistral (gardé pour mémoire)

### Une seule fois : la clé, chiffrée

La clé de l'API est versionnée **chiffrée** dans `cles.chiffre.env`, avec
[SOPS](https://github.com/getsops/sops) (licence MPL 2.0) et
[age](https://github.com/FiloSottile/age) (licence BSD). Le fichier `.env` en clair n'est
jamais versionné, et un test (`tests/test_documentation.py`) échoue si une clé en clair
apparaît.

Dans PowerShell, à la racine du dépôt :

```powershell
winget install -e --id FiloSottile.age
winget install -e --id Mozilla.SOPS
# fermer puis rouvrir PowerShell
mkdir $env:APPDATA\sops\age
age-keygen -o $env:APPDATA\sops\age\keys.txt     # affiche « Public key: age1... »
```

- La **clé publique** (`age1…`) va dans `.sops.yaml`. Elle sert seulement à chiffrer et peut être publique.
- Le fichier **`keys.txt` est secret** : il ne va jamais dans le dépôt. Faites-en une copie de
  secours, par exemple dans un gestionnaire de mots de passe : sans lui, `cles.chiffre.env`
  devient illisible.

Créer le fichier chiffré, sans jamais écrire la clé en clair dans le dépôt :

```powershell
sops edit cles.chiffre.env
```

Un éditeur s'ouvre. Écrire une seule ligne, `MISTRAL_API_KEY=` suivi de la clé, puis
enregistrer et fermer. SOPS chiffre la valeur à l'enregistrement. Si la clé fuit, la
révoquer dans la console Mistral et en créer une autre.

### À chaque lancement

```powershell
git pull
sops exec-env cles.chiffre.env "python tools/appeler_mistral.py --test"
sops exec-env cles.chiffre.env "python tools/appeler_mistral.py results/documentation/conception/consignes.jsonl"
git add results/documentation
git commit -m "Mécanisme 7 : réponses du modèle (conception)"
git push
```

`sops exec-env` déchiffre la clé **en mémoire** et la transmet au script, sans l'écrire
sur le disque. Si le script est interrompu, il suffit de le relancer : il reprend où il
s'était arrêté.
