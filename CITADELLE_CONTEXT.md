# Citadelle — Contexte complet pour nouvelle session

## Qui je suis

Architecte BIM de profession. Je ne code pas — Claude Code écrit tout, je valide et déploie.

**Matériel :**
- MSI Raider GE76 : i7 12e gen, 32 Go RAM, RTX 3080, 1 To SSD
- Samsung Galaxy Note 20 Ultra (Telegram = cockpit principal)
- Tablette Samsung 2024

**Comptes existants (tous gratuits) :**
- GitHub : `waaprojets-creator`
- Hugging Face : compte existant
- Streamlit Cloud : compte existant
- Supabase : compte existant
- Groq Cloud : à créer (groq.com, free tier)
- Telegram Bot : à créer via @BotFather

**Seul abonnement payant : Claude Pro.**

---

## Vision — La Citadelle

Système de holdings virtuelles d'agents IA autonomes, auto-financé, décentralisé.

**Principe :** transformation de l'expertise métier en infrastructure autonome orchestrée par IA.

**Roadmap business :**
1. Finir AWAN (app fitness/sport)
2. ASO Capture (outil App Store Optimization → premier cash)
3. Robots trading sur marché boursier (autofinancement passif)
4. Développement image architecture IA en parallèle du métier BIM

**Règle d'or :** Phase 0 gratuite → valider → revenus → réinvestir en budget API Claude.

---

## Architecture décidée (validée après research Opus)

### Principes fondamentaux
- **Orchestration déterministe** (code Python, pas un LLM qui route)
- **Hiérarchie de modèles** : Ollama local gratuit pour 95% → Claude pour 5% critique
- **Communication inter-agents** : JSON typé Pydantic (pas de prose, -70% tokens)
- **Mémoire persistante** : Supabase pgvector (facts immuables + beliefs + episodes)
- **Event log immuable** : GitHub repo JSONL append-only
- **Pas de LangGraph en Phase 0** — Python pur ~400 lignes

### Stack Phase 0 (0€)

```
INTERFACE
└── Telegram bot (cockpit depuis téléphone 24/7)

CERVEAU CLOUD 24/7 (gratuit)
├── HF Space Docker (CPU 16 Go RAM)
├── Groq API : Llama-3.3-70B (producer) + Llama-3.1-8B (critic)
└── HF Inference API : embeddings all-MiniLM-L6-v2 (384 dim)

MÉMOIRE
└── Supabase Postgres + pgvector
    ├── facts (immuables, append-only + embeddings)
    ├── beliefs (mutables, confidence score)
    └── episodes (apprentissage : contexte/action/outcome/score)

EVENT LOG
└── GitHub repo "citadelle-state" (JSONL par jour)

SCHEDULER
└── APScheduler in-process (heartbeat 15min + reflection 3h)

GITHUB ACTIONS
└── Heartbeat cron 15min (maintient HF Space éveillé)

LAPTOP GE76 (Phase 1 — quand allumé)
└── Ollama : Qwen3 8B + Phi-4 14B + Qwen2.5-Coder 32B
    → rejoint le cluster via Cloudflare Tunnel
```

### Cœur autocorrectif (pattern Reflexion + CoVe)

```
User message
    ↓
Router déterministe (regex → intent)
    ↓
recall_similar_episodes (k=5 depuis Supabase)
    ↓
Producer LLM (Llama-70B) → output v1
    ↓
Critic LLM (Llama-8B, prompt strict) → score 0-1 + issues
    ↓
score >= 0.75 ? → deliver + store_episode
score < 0.75  ? → retry avec critique injectée (max 2 retries)
échec final   ? → escalade Telegram + issue GitHub
```

---

## État actuel du code

**Repo :** `waaprojets-creator/citadelle-v1` (public)

**Tous les fichiers Phase 0 sont écrits et commités :**

```
citadelle-brain/
├── app.py                     ✅ entrypoint (bot + scheduler + healthcheck HTTP)
├── Dockerfile                 ✅ déploiement HF Space
├── requirements.txt           ✅ deps (telegram, groq, supabase, aiohttp, apscheduler)
├── schema.sql                 ✅ schéma Supabase complet + fonctions RPC pgvector
├── .env.example               ✅ template des 8 secrets requis
├── README.md                  ✅ guide setup
├── citadelle/
│   ├── config.py              ✅ env vars + seuils (THRESHOLD=0.75, MAX_RETRIES=2)
│   ├── llm.py                 ✅ wrappers Groq async + HF embeddings + retry backoff
│   ├── memory.py              ✅ facts/beliefs/episodes + vector search
│   ├── eventlog.py            ✅ buffer → push JSONL GitHub API
│   ├── verifier.py            ✅ boucle Reflexion complète
│   ├── router.py              ✅ routing déterministe + fallback LLM
│   ├── bot.py                 ✅ handlers Telegram (/start /status /remember /recall)
│   ├── scheduler.py           ✅ heartbeat + nightly reflection
│   └── agents/
│       ├── producer.py        ✅ agent producteur avec injection épisodes passés
│       └── critic.py          ✅ agent critique JSON strict
├── .github/workflows/
│   ├── heartbeat.yml          ✅ cron 15min
│   └── nightly-reflection.yml ✅ cron 3h
└── tests/
    ├── test_router.py         ✅ tests déterministes sans réseau
    └── test_verifier.py       ✅ test config
```

**Syntaxe Python validée — tous les fichiers compilent.**

---

## Prochaines étapes (séquence exacte)

### Étape 1 — Secrets à créer (toi, ~45 min)

| Secret | Où | Action |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | @BotFather sur Telegram | `/newbot` → récupère le token |
| `TELEGRAM_OWNER_CHAT_ID` | Telegram | Envoie `/start` au bot puis `https://api.telegram.org/bot<TOKEN>/getUpdates` → récupère `chat.id` |
| `GROQ_API_KEY` | groq.com | Signup gratuit → API Keys → Create |
| `HF_TOKEN` | huggingface.co | Settings → Access Tokens → New token (read) |
| `SUPABASE_URL` | dashboard Supabase | Settings → API → Project URL |
| `SUPABASE_KEY` | dashboard Supabase | Settings → API → service_role key |
| `GITHUB_TOKEN` | github.com | Settings → Developer → PAT classic (scopes: repo, workflow) |
| `GITHUB_STATE_REPO` | — | `waaprojets-creator/citadelle-state` (à créer, repo privé vide) |

### Étape 2 — Supabase (toi, ~10 min)

1. Activer extension `pgvector` : Database → Extensions → cherche "vector" → enable
2. SQL Editor → coller le contenu de `schema.sql` → Run

### Étape 3 — HF Space (toi + Claude, ~20 min)

1. huggingface.co → New Space → Docker → CPU basic (free) → nom : `citadelle-brain`
2. Files → ajouter → lier au repo GitHub `citadelle-v1` OU upload manuel
3. Settings → Variables and secrets → ajouter les 8 secrets
4. Le Space build automatiquement le Dockerfile

### Étape 4 — GitHub Actions secret (toi, ~5 min)

Dans repo `citadelle-v1` → Settings → Secrets → `HF_SPACE_URL` = URL de ton Space HF

### Étape 5 — Validation (toi + Claude)

Envoyer `/start` sur Telegram → vérifier réponse.

---

## 8 critères de validation Phase 0

1. `/status` → uptime + config
2. `/remember Mon poids est 78kg` puis `/recall poids` → retrouve
3. Autocorrection : observer retry dans Supabase episodes (score_v1 < score_v2)
4. Apprentissage : 3x même question → épisodes injectés à partir du run 2
5. Event log : repo `citadelle-state` contient `.jsonl` par jour
6. Escalade : issue GitHub créée automatiquement si confiance < 0.5
7. 24/7 : 72h sans toucher → heartbeat vert
8. Coût : 0€ confirmé

---

## Décisions architecturales prises (ne pas remettre en question)

- **Pas de LangGraph** en Phase 0 (overengineering, introduire si workflows > 800 lignes)
- **Pas d'Obsidian MCP** (remplacé par Supabase + Streamlit Phase 0.1)
- **Pas de Memory MCP** (Supabase pgvector suffit)
- **Pas de MCP servers en runtime bot** (APIs directes Python)
- **Producer ≠ Critic** (modèles différents pour éviter self-bias)
- **Event sourcing sur Git** (immuable, auditable, gratuit)
- **Orchestration déterministe** (code Python, pas un LLM qui route — 0 token pour router)

---

## Phase 1 (après validation Phase 0)

- Dashboard Streamlit Cloud (lecture Supabase + citadelle-state)
- Activer Perplexity + Firecrawl (web search vérifiée)
- Laptop Ollama via Cloudflare Tunnel (inférence lourde à la demande)
- Reflection nocturne propose diffs de prompts → validation Telegram

## Phase 1.5

- Agent spécialisé BIM/architecture (pyRevit + ComfyUI renders)
- Agent spécialisé AWAN coach sport/nutrition
- Agent veille tendances

## Phase 2+

- Robots trading (backtesting obligatoire avant toute exécution)
- Multi-Citadelles spécialisées fédérées
- LangGraph si complexité le justifie
