# job-hunt

<p align="center">
  <img width="100%" src="docs/assets/banner.png" alt="job-hunt banner: find jobs, triage them and tailor a résumé to each one, with the flow /busca, /triagem, /curriculo, /enviei.">
</p>

![language](https://img.shields.io/badge/language-Python%203-3776AB?style=flat-square&labelColor=1B2632)
![runtime](https://img.shields.io/badge/runtime-Claude%20Code-2557D6?style=flat-square&labelColor=1B2632)
![ui](https://img.shields.io/badge/ui-Streamlit-FF4B4B?style=flat-square&labelColor=1B2632)
[![license](https://img.shields.io/badge/license-MIT-8A6A3F?style=flat-square&labelColor=1B2632)](LICENSE)

**job-hunt is a local assistant that finds job posts, scores them against your own profile and writes a tailored PDF résumé for each one.** It is for people who want help with the search and still send every application themselves.

It runs inside Claude Code with your subscription. No API key is needed.

<p align="center">
  <img width="100%" src="docs/assets/hld.png" alt="High-level design: you run slash commands in Claude Code or browse a local Streamlit page, which calls claude -p. Both read and write the private folder on your machine. Claude Code sends profile and job text to the Claude model and searches jobs on LinkedIn and the Rebase API.">
</p>

*A simplified view. See [Architecture](#architecture) for the decisions behind it.*

## Screenshots

These screenshots use fictitious jobs, companies and résumés, created only in a local `private/` folder.

<p align="center">
  <img width="100%" src="docs/assets/ui-vagas.png" alt="Vagas page: the latest search lists three fictitious job posts, with a form to triage a new one.">
</p>

<p align="center">
  <img width="100%" src="docs/assets/ui-curriculos.png" alt="Currículos page: a generated fictitious résumé listed with its score of 8.5 out of 10.">
</p>

<p align="center">
  <img width="100%" src="docs/assets/ui-tracker.png" alt="Tracker page: a table of three fictitious applications with date, company, role, source, type and link.">
</p>

## Why

Automate job search, triage and tailored résumés while you keep sending applications by hand. Each job post is checked against a profile you write, the résumé only claims facts from that profile, and nothing is sent on your behalf.

## Features

- `/busca` searches LinkedIn through your browser and the Rebase job catalogue, then saves up to 50 posts, unscored, with the reasons for each discard.
- `/triagem` scores a post from 1 to 10 against your profile and lists the requirements you do not cover. It asks you about each gap, records your answer in the profile and saves the job text for later.
- `/curriculo` writes a PDF résumé in English or Portuguese. A separate evaluator reviews it up to three times and flags unsupported claims, and an anti-invention check blocks facts that are not in your profile. A version with an unsupported claim is never delivered.
- `/enviei` records an application you already sent in `private/tracker.csv`.
- `make ui` opens a Streamlit page on `localhost` to read the jobs, the résumés and the tracker.

## Getting started

Prerequisites:

- Linux or WSL2, with `python3` (tested with 3.12) and `make`.
- The Claude Code CLI (`claude`), signed in with a Claude subscription. Cost: your subscription.
- LaTeX for the PDF. On Debian or Ubuntu, `make doctor` prints the exact `apt` command.
- Chromium for `/busca`. The default path is `/snap/bin/chromium`; set `JOBHUNT_CHROMIUM` to change it.
- A free Rebase account token, if you want the Rebase catalogue. Cost: none.

```sh
git clone https://github.com/paulo-valleriote/job-hunt.git
cd job-hunt
JOBHUNT_SOURCE_DIR=/path/to/your/data make setup   # optional: copies your files once
make doctor                                          # checks the environment
cp busca.example.yaml busca.yaml                     # then replace each EXEMPLO value
make check-config
```

`make setup` clones the upstream project into `vendor/`, creates a virtual environment, installs `requirements.txt` and creates `private/`. It never overwrites a file that already exists. Without `JOBHUNT_SOURCE_DIR`, it only creates the folders.

Fill in these files before running `/busca` or `/triagem`. Both refuse to run while they hold placeholders:

- `busca.yaml`, your search criteria.
- `private/perfil/vagas_excluidas.md`, companies and recruiters to avoid.
- `private/perfil/profile_truth.md`, the only source of facts about you.

## Usage

Run these inside Claude Code, from the project folder:

```text
/busca
/triagem https://www.linkedin.com/jobs/view/<id>/   # or the number from the last search
/curriculo <number, job link or pasted text> --en
/enviei Acme | Backend Engineer | https://example.com/job
```

You review each résumé, then send the application on the company's site yourself. Start the local page with:

```sh
make ui
```

Open `http://localhost:8501`. The page calls the same commands as the terminal flow.

## Architecture

| Concern | How | Why |
|---|---|---|
| Engine | Claude Code runs the slash commands; the UI calls `claude -p` | Uses your subscription, so no API key is stored |
| Data | Plain files in `private/`, ignored by git | Your data stays out of the repository |
| Job sources | Chromium with a dedicated profile, on `127.0.0.1:9222`, read by the `chrome-devtools` MCP; Rebase API over HTTPS | LinkedIn has no public API for this use |
| Upstream | `meu-emprego-novo` is cloned into `vendor/` and never modified | Reuses its prompts and templates; see [License](#license) |
| Human step | The assistant never submits an application | You stay responsible for what you send |

The full design record is in [`.scratch/job-hunt/spec.md`](.scratch/job-hunt/spec.md). The Portuguese user guide is in [`docs/guia.md`](docs/guia.md).

**Data flow.** Files stay on your machine. When a command runs, Claude reads your profile and the job text it works on, and that content is sent to the Claude model.

## Limitations

- Job search depends on your LinkedIn login and on the page layout that `scripts/linkedin_vaga.js` reads. If LinkedIn changes its page, `/busca` can miss or misread posts.
- Applications are sent by hand. The project never submits a form or a message.
- There is no backup. `private/` is the only copy of what the project generates. Copy it yourself.
- It needs Claude Code with a Claude subscription, and each command uses that subscription's usage.
- The anti-invention check lowers the risk of an invented claim but does not remove it. Read each PDF before you use it.
- Status: personal project. There is no CI, and the tests use fake data and fake APIs.

## Development

```sh
make test                 # all tests, Python and shell
make test-setup           # setup script tests
make test-doctor          # environment check tests
make test-config          # configuration validation
make test-busca           # search rules
make test-triagem         # triage
make test-curriculo       # résumé generation
make test-avaliador       # evaluator loop
make test-anti-invencao   # anti-invention check
make test-enviei          # tracker
make test-ui test-ui-curriculos   # Streamlit logic, without a browser
```

The tests use temporary folders, fake data and fake APIs. `make setup` enables the pre-commit hook in `.githooks/`, which runs `make test`.

## Links

- Upstream: [R238Company/meu-emprego-novo](https://github.com/R238Company/meu-emprego-novo), MIT licensed, cloned into `vendor/` by `make setup`.
- Portuguese guide: [`docs/guia.md`](docs/guia.md).

## License

[MIT](LICENSE). The upstream project `meu-emprego-novo` is also MIT licensed, copyright Rushi Chaudhari and R238. It is not copied into this repository.

---

Built by Paulo Valleriote · [GitHub](https://github.com/paulo-valleriote) · [LinkedIn](https://www.linkedin.com/in/paulovalleriote)
