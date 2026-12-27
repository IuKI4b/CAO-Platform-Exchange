# Architecture et flux de conversion

Ces diagrammes Mermaid sont versionnés avec le projet et s'affichent directement
dans les visionneuses Markdown compatibles, notamment GitHub.

## Architecture technique

Les traits pleins représentent les services et échanges présents dans la
configuration ou le code actuels. Les traits pointillés signalent une intégration
prévue, mais pas encore réalisée dans le code Laravel.

```mermaid
flowchart LR
    client["Navigateur client / admin"]
    stripe["Stripe<br/>service externe"]

    subgraph compose["Docker Compose — réseau interne"]
        caddy["web · Caddy<br/>HTTP :8080"]
        app["app · Laravel / PHP-FPM<br/>Inertia, Vue, Filament"]
        vite["vite · Node.js<br/>dev server :5173"]
        queue["queue · Laravel Horizon"]
        scheduler["scheduler · Laravel schedule:work"]
        reverb["reverb · WebSocket :8081"]
        api["python-api · FastAPI<br/>API interne :8000"]
        worker["python-worker · Celery<br/>conversions"]
        redis[("Redis 8<br/>broker + résultats Celery")]
        mysql[("MySQL 8.4<br/>textile + analytics")]
        s3[("RustFS<br/>API S3 :9000 · console :9001")]
        phpmyadmin["phpMyAdmin<br/>HTTP :8082"]
        mailpit["Mailpit<br/>SMTP + interface :8025"]
        volumes[("Volumes persistants<br/>MySQL · Redis · S3")]

        caddy -->|"FastCGI :9000"| app
        app --> mysql
        app --> redis
        app --> s3
        app -.->|"appel interne /jobs à intégrer"| api
        app -.->|"diffusion d'événements à intégrer"| reverb
        queue -->|"Horizon consomme"| redis
        api -->|"Celery .delay()"| redis
        worker -->|"consomme les tâches"| redis
        worker -->|"télécharge entrée / dépose résultat"| s3
        app -->|"SMTP configuré"| mailpit
        phpmyadmin --> mysql
        mysql --- volumes
        redis --- volumes
        s3 --- volumes
    end

    client -->|"HTTP :8080"| caddy
    client -.->|"assets en développement :5173"| vite
    client -->|"console S3 :9001"| s3
    client -->|"interface :8082"| phpmyadmin
    client -.->|"WebSocket :8081"| reverb
    stripe -.->|"Checkout et webhook à intégrer"| app
```

### Repères

- Le service `python-api` expose `/health`, `/formats` et `/jobs`. Les routes
  `/formats` et `/jobs` exigent le jeton interne.
- `python-api` place les conversions dans Celery via Redis ; `python-worker`
  récupère l'entrée sur S3, exécute le pipeline puis dépose le résultat sur S3.
- `queue`, `scheduler`, `reverb`, Stripe, l'envoi de mail depuis Laravel et le
  front de conversion font partie de la configuration ou de la cible du projet.
  Leur orchestration métier complète n'est pas encore présente dans les routes et
  contrôleurs Laravel actuels.
- La console RustFS est publiée sur le port `9001`. L'API S3 sur `9000` est
  accessible sur le réseau Docker, sans publication de port dans Compose.
- `vite` sert le front en développement ; les assets de production sont construits
  par la cible `make assets`.

## Cycle de vie d'une conversion

Le chemin en traits pleins correspond au service Python actuellement implémenté.
Le parcours en pointillés représente le flux métier cible décrit dans le README.

```mermaid
flowchart TD
    start(["Client"])
    upload["Sélection des formats<br/>et envoi du fichier"]
    laravel["Laravel : créer le job<br/>et stocker le fichier"]
    checkout["Stripe Checkout"]
    webhook["Webhook de paiement<br/>job → queued"]
    callapi["Appel authentifié<br/>POST /jobs"]
    api["FastAPI<br/>validation du jeton"]
    enqueue["Création de la tâche Celery"]
    broker[("Redis<br/>file + backend de résultats")]
    worker["Celery worker"]
    download["Télécharger l'entrée<br/>depuis le stockage S3"]
    convert["Pipeline Python<br/>extraction ZIP sécurisée<br/>et conversion"]
    decision{"Conversion réussie ?"}
    error["Retour tâche<br/>status: error"]
    output["Déposer le résultat<br/>sur le stockage S3"]
    result["Résultat Celery : clé S3<br/>et rapport"]
    finalize["Laravel : mettre à jour le job,<br/>notifier et fournir une URL signée"]
    done(["Téléchargement client"])

    start -.-> upload
    upload -.-> laravel
    s3[("Stockage S3")]
    laravel -.->|"téléverser l'entrée"| s3
    laravel -.-> checkout
    checkout -.-> webhook
    webhook -.-> callapi
    callapi -.-> api

    api --> enqueue
    enqueue --> broker
    broker --> worker
    worker --> download
    s3 -->|"fichier d'entrée"| download
    download --> convert
    convert --> decision
    decision -->|"non"| error
    error --> broker
    decision -->|"oui"| output
    output --> s3
    s3 -->|"clé du résultat"| result
    result --> broker

    broker -.->|"récupération du résultat à intégrer"| finalize
    finalize -.-> done

    classDef planned fill:#fff4d6,stroke:#b7791f,stroke-dasharray:5 5,color:#422006
    classDef implemented fill:#e6f4ea,stroke:#2e7d32,color:#12351a
    class start,upload,laravel,checkout,webhook,callapi,finalize,done planned
    class api,enqueue,broker,worker,download,convert,decision,error,output,result,s3 implemented
```

Le worker renvoie son résultat au backend Celery ; le code actuel ne rappelle pas
Laravel après la conversion. Le webhook Stripe, la création/synchronisation du job
Laravel et sa notification restent donc à implémenter pour relier les deux parties
du flux.
