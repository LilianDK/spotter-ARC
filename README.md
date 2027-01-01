# spotter-ARC

Overview of the tenders that are currently being discovered and evaluated for a bid, with analysis of the documents by a local LLM.
The technology follows quackflow-F14, the look app-portal (dark only). **Prototype.**

```
Browser ──► app (FastAPI, :8766) ──► extractor (:8001)   documents → text with location
                     ├────────────► local LLM /v1/chat/completions and /v1/embeddings
                     └────────────► reranker (llama.cpp, :8080, optional)   re-sort matches in the chat
```

## Getting started

```bash
docker login dhi.io            # once, with a free Docker account
docker compose up -d --build   # http://localhost:8766
```

The base images are [Docker Hardened Images](https://docs.docker.com/dhi/) from `dhi.io`. The containers run without root rights. On
Linux without Docker Desktop, therefore write `APP_USER=<uid>:<gid>` into `.env`, matching the owner of `data/`, otherwise the app
cannot save there. Files of a version before 0.11.0 still belong to root: `sudo chown -R <uid>:<gid> data`.

Without Docker:

```bash
pip install -r requirements-dev.txt
(cd app && LOGIN=false DATA_DIR=../data uvicorn main:app --port 8766 --reload)
pytest
```

For the analysis, also put into `.env`: `LLM_BASE_URL` (with `/v1` at the end), `LLM_MODEL` and, if needed, `LLM_API_KEY`. Without Docker
the extractor runs separately: `(cd extractor && uvicorn main:app --port 8001)`. `tools/mock_llm.py` replaces the LLM for trying things out.

## Languages

The interface is available in German and English, on the overview and in the analysis. The button in the header shows the language you can switch
to (“EN” or “DE”). The browser remembers the choice for all pages; without one, the app starts in German. Switching keeps everything that has been typed.

- The switch covers the interface, the messages of the server, numbers and dates.
- Notes and custom text fields are translated in both directions, see below. Titles, names, prompts and everything the AI wrote stay as they are. Management reports and downloaded files stay in German.

German is the language in the code. The English texts are in `app/static/js/lang-en.js` (German text → English text), and `app/static/js/lang.js`
applies them to the page. Elements with `translate="no"` are never translated. `tests/test_lang.py` fails if a text of the pages or a message of the
server has no English version.

### Translation of the entries

In what people enter, German and English have equal rank. Whoever changes a text in one language makes it the source, and the connected LLM overwrites the other version in the background. A translation never starts another one.

- **Fields:** the note of a tender, custom fields of the type “Text” and the notes in the worklist of an analysis. Entries of fewer than three words are the same in both languages.
- **Not translated:** titles, clients, sources, people, names of fields and departments, options, uploaded documents, everything the AI wrote, criteria, anatomy, rules of the risk light and prompts, and the chat, because a delay there would disturb the conversation.
- **Storage:** the app stores the wording someone wrote. The translation is only for display.
- **Without a model:** the text is saved, both languages show the original, and the page says “Übersetzung ausstehend” (translation pending). The app tries again after every save and every 5 minutes. Texts from before this function count as German and are translated the same way.
- **Check:** an answer that is empty, far too long or short, or that has lost a number is rejected, and the translation stays pending until the next restart or change.
- **Lineage:** `data/translations.db` records source, translation, direction, time, model, prompt version and person of every translation. The pages show the list under “Übersetzungen” (translations), the API under `GET /api/tenders/{id}/translations` and `GET /api/analyse/opportunities/{id}/translations`, both only after login. The server log contains direction, model and prompt version, but neither texts nor IDs or names. If a tender or an analysis is deleted, its translations are deleted as well.
- **API:** the header `X-Language: de` or `en` sets the language of these texts in requests and answers, without it German applies.

The rules and the prompt are in `app/bilingual.py`, the storage is in `app/bilingual_texts.py`, and `app/translations.py` connects both to the data of the app.

## Analysis of the documents

The **Analysis** area comes from [probe-ARC](https://github.com/LilianDK/probe-ARC), where sequence and limits are described in detail. In spotter-ARC the following applies:

- The code is in `app/analysis/` and `app/static/analyse/`, all calls are under `/api/analyse`.
- “View only” reads evaluations and asks questions in the chat. “View and create” evaluates documents. Only the admin may change prompts and delete.
- Data is stored under `analyse/` in the data folder: prompts, legal objections, reports and evaluations including the extracted text, in plain text and visible
  to all users. The original files are not stored.
- An evaluation belongs to at most one tender (`analysis_id`). New documents replace it, ticks and notes stay.
- **Risk traffic light:** The AI rates individual clauses and recognises topics. `app/analysis/risk.py` calculates the colour without AI, using the
  rules under `#admin-ampel`. The first one that applies counts: red, yellow, green. Thresholds take effect immediately, levels and new topics only from
  the next evaluation. If something is missing from the review, there is no green. Expected objections from Legal do not count.
- A running evaluation stops when the tab is closed or reloaded.
- The chat needs an embedding model; with Ollama, run `ollama pull bge-m3` once. Without it, the chat only searches by keywords.
- Settings for the chat are in [`steering.toml`](charts/spotter-arc/steering.toml), address and model of the AI in the Helm values under `llm`.
- Results come from a language model. It can overlook clauses and does not replace legal advice.

### Taking over data from probe-ARC

Once, as soon as version 0.8.0 is running. Prompts, legal objections, reports and evaluations are taken over. Existing data in spotter-ARC
stays unchanged, probe-ARC is only read. Afterwards the evaluations can be assigned to a tender on their page.

```bash
kubectl exec -n probe-arc deploy/probe-arc-app -- tar -c -C /data . \
  | kubectl exec -i -n spotter-arc deploy/spotter-arc-app -- python -m analysis.takeover
```

Evaluations taken over only get a risk traffic light when their documents are evaluated again.

## Docker Hub

The workflow `.github/workflows/docker-hub.yml` tests and builds on every push to `main` and uploads the images
`<user>/spotter-arc` and `<user>/spotter-arc-extractor` (tags `latest` and `sha-…`, with Git tags such as `v1.0.0` also `1.0.0`). For this, create the secret
`DOCKERHUB_TOKEN` once under *Settings > Secrets and variables > Actions*. The user name is in the workflow (`DOCKERHUB_USER`).
With the same token the workflow gets the hardened base images from `dhi.io`. Pull requests from forks have no access to it; only the tests
run there.

Start the finished image:

```bash
docker run -d -p 8766:8000 -e DATA_DIR=/data -e LOGIN=false -v spotter-data:/data <user>/spotter-arc:latest
```

The image runs as the user `nonroot` (65532) and has neither a shell nor apt, but contains pip from the base image. Release a volume from a version before 0.11.0
once: `docker run --rm -v spotter-data:/data alpine chown -R 65532:65532 /data`.

## Release notes

New features and corrections of every version are in [`CHANGELOG.md`](CHANGELOG.md) and, together with the SBOM, under *Releases* on
GitHub. A test fails if the section for the version in `app/VERSION` is missing.

## SBOM

The SBOM (software bill of materials) lists all packages in the image with version and licence, in SPDX format. It is created automatically
with every build: for both architectures on the image on Docker Hub, and for `linux/amd64` also as the file
[`sbom/spotter-arc.spdx.json`](sbom/spotter-arc.spdx.json), for the extractor as `sbom/spotter-arc-extractor.spdx.json`. To read it from the image:

```bash
docker buildx imagetools inspect <user>/spotter-arc:latest --format '{{ json (index .SBOM "linux/amd64").SPDX }}'
```

Direct Python dependencies are in `app/requirements.in`, all exact versions in the `app/requirements.txt` generated from it.

## Kubernetes with Helm and Argo CD

Push to `main` → tests → image on Docker Hub → tag in [`values-prod.yaml`](charts/spotter-arc/values-prod.yaml) → Argo CD syncs.
Values for the form in Argo CD:

| Field | Value |
|---|---|
| Repository URL | `https://github.com/LilianDK/spotter-ARC` |
| Revision | `main` |
| Path | `charts/spotter-arc` |
| Cluster URL | `https://kubernetes.default.svc` |
| Namespace | the same one that contains HTTPRoute and ListenerSet of the platform |
| Helm → Values Files | `values-prod.yaml` |

In the cluster the app runs without a sign-in (`auth.login: false` in `values-prod.yaml`). To switch it on again, enter `true` there and
first create the secret with the credentials in the same namespace. If it is then missing, nobody gets in. Restart the pod after a change to the
secret.

```bash
kubectl create secret generic spotter-arc-auth -n <namespace> --from-literal=admin-password='<your own password>'
```

If the AI needs a key or Langfuse should run as well, a second secret `spotter-arc-ai` is added with `LLM_API_KEY`, `EMBED_API_KEY`,
`RERANK_API_KEY`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`, each only if needed.

The app is reachable from outside through an HTTPRoute of the platform to the service `spotter-arc` (port 80).
If the route names no namespace in `backendRefs`, the service must be in the same namespace as the route.
The app runs under a subpath (e.g. `/spotter`) if the route removes the prefix (`URLRewrite` to `/`).
The data is on a PVC, so exactly one pod runs. The PVC is kept when the app is deleted.
In the cluster the containers run as user 10001 as before (`charts/spotter-arc/templates/_helpers.tpl`), and existing data stays
readable. `kubectl exec … sh` no longer works; use `kubectl debug` to look inside.

## Current state

- Status: Discovered, Under evaluation, Bid, No-Bid. The view “Current” shows the first two.
- Phase of every tender: Forming, Storming, Norming, Performing (after Tuckman), independent of the status.
  The explanations are in `app/static/js/state.js` (`PHASE_HELP`).
- For every tender, two departments report whether they want to bid or decline (otherwise “Open”). Everyone sees both
  answers, but only the department itself or the admin may change them. The status of the tender is not affected.
  The admin assigns the real names; they are only in the data folder and never in the code or image.
- Admin view (`#admin`): names of the departments, custom fields of type text, number, date, yes/no or selection, test users and the rules of the risk traffic light.
- **Without sign-in (prototype):** With `LOGIN=false`, which is how the app runs in the cluster and with Docker Compose, anyone who can reach the address
  can read, change and delete everything. Access must then be limited by the network.
- **With sign-in:** If `LOGIN` is not `false`, nothing can be read without signing in. “Admin” signs in with `ADMIN_PASSWORD` and assigns passwords
  to the test users. Sign-ins last 12 hours and end with every restart. There is no central sign-in through app-portal yet.
- Rights: “View only” may read and answer for its own department. “View and create” may also create and
  change tenders and create fields. Everything else, including deleting, is reserved for the admin, who can try out the rights with “View as”.
- Other systems create tenders with `POST /api/tenders` and the header `Authorization: Bearer <INTAKE_TOKEN>`. The key
  is in the secret under `intake-token` and allows only this one call. Without sign-in it is not checked.
- “File from probe-ARC” creates a tender from a file downloaded there (probe-ARC 0.16.0 or later). A direct connection is not necessary. The upload in the analysis recognises these files as well.
  If the title already exists, nothing is created.
- Entries are maintained by hand and stored in `data/*.json`.
- At the first start, fictitious entries marked as “Example” appear.
- Not included yet: connection to a data source, central sign-in.
