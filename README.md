# Citadelle — Phase 0

Système agentique autocorrectif, autovérificateur, autonome dans l'apprentissage.

## Architecture

```
Telegram → HF Space (24/7) → Groq (Llama 70B)
                ↓
          Verifier (Mixtral critique)
                ↓
          Supabase (mémoire + apprentissage)
                ↓
          GitHub (event log immuable)
```

## Setup initial (à faire manuellement)

### 1. Comptes & secrets

| Service | Action |
|---|---|
| GitHub | Créer 2 repos privés : `citadelle-brain`, `citadelle-state`. Token PAT classic (scopes `repo`, `workflow`) |
| Supabase | Activer extension `pgvector` (Database > Extensions). Récupérer `SUPABASE_URL` + `SUPABASE_SERVICE_KEY` |
| Telegram | @BotFather → `/newbot`. Récupérer `TELEGRAM_BOT_TOKEN`. Démarrer une conv, récupérer ton `chat_id` via `https://api.telegram.org/bot<TOKEN>/getUpdates` |
| Groq | groq.com → signup gratuit → générer `GROQ_API_KEY` |
| HF | Créer Space Docker, hardware CPU basic (free, 16Go RAM) |

### 2. Schéma Supabase

Exécuter le contenu de `schema.sql` dans Supabase SQL Editor.

### 3. Secrets HF Space

Dans Settings du Space :
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_OWNER_CHAT_ID`
- `GROQ_API_KEY`
- `HF_TOKEN` (pour embeddings Inference API)
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `GITHUB_TOKEN` (PAT)
- `GITHUB_STATE_REPO` (ex: `tonuser/citadelle-state`)

### 4. Déploiement

Push `citadelle-brain` → HF Space build auto via Dockerfile.

## Commandes Telegram

- `/start` — initialiser
- `/status` — uptime + santé
- `/remember <texte>` — mémoriser un fait
- `/recall <requête>` — recherche sémantique mémoire
- texte libre → conversation auto-vérifiée

## Validation Phase 0

Voir `/root/.claude/plans/oui-fait-un-plan-structured-candy.md` — 8 critères.

## Coût

0€. Tout sur free tiers : HF Spaces, Supabase, Groq, GitHub.
