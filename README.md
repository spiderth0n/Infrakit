# Infrakit

Infrastructure-as-code starter kit: reusable **OpenTofu/Terraform-compatible** modules, a Python CLI wrapper, an **MCP server** and a responsive **PWA dashboard** that works on desktop and phones.

- **Modules** (`modules/`): `static_site` (S3 + CloudFront), `vm_web` (EC2 web server), `dns` (Route 53 records), `postgres` (private encrypted RDS).
- **Examples**: `examples/aws` (all four modules together) and `examples/docker-compose` (nginx + Postgres locally, no cloud).
- **CLI**: `infrakit plan | apply | destroy | status` shells out to `tofu` (preferred) or `terraform`, with `--dry-run`.
- **MCP tools**: `list_modules`, `plan`, `apply` (needs `confirm=true`), `status`, `destroy` (needs `confirm=true`).
- **Dashboard**: installable PWA that reads plan/state JSON and lists resources.
- **CI**: fmt, validate and plan on pull requests. Never applies, needs no cloud secrets.

## Quick start

```bash
make install            # venv + pip install -e ".[dev]"
make test               # offline; tofu is mocked
make demo               # dry-run of plan/apply/status/destroy
.venv/bin/infrakit modules
```

With OpenTofu (or Terraform) installed:

```bash
.venv/bin/infrakit plan examples/aws --var offline_plan=true   # no AWS credentials needed
.venv/bin/infrakit dashboard examples/aws                      # http://127.0.0.1:8000
.venv/bin/infrakit apply examples/aws                          # asks you to type 'yes' (needs real AWS credentials)
.venv/bin/infrakit destroy examples/aws --dry-run
```

`offline_plan=true` makes the AWS provider skip credential and account lookups so a plan works anywhere. For a real deployment, leave it off, set your own VPC/subnet/AMI/zone ids and use normal AWS credentials.

Local stack without any cloud: `cd examples/docker-compose && docker compose up -d` (site on http://localhost:8080).

### CLI behaviour

| Command | What it runs |
| --- | --- |
| `plan [path]` | `init`, `plan -out`, `show -json`; saves `.infrakit/plan.json` and prints a change summary |
| `apply [path]` | `init`, `apply -auto-approve` after you confirm (`-y` to skip the prompt) |
| `destroy [path]` | `init`, `destroy -auto-approve` after you confirm |
| `status [path]` | `show -json`; saves `.infrakit/state.json` and lists tracked resources |
| `--dry-run` | prints the exact commands, runs nothing (works without tofu installed) |

Set `INFRAKIT_BIN` to force a binary. Mutating commands refuse to run non-interactively without `--yes`.

## Desktop and mobile usage

**Desktop**: run `infrakit dashboard <dir>`, open the URL, and use the browser's *Install* button to get a standalone app window. The MCP server runs under Claude Desktop or any MCP client (see Replin below).

**Mobile**: the dashboard is mobile-first (works from 360px wide), supports dark mode and safe areas, and works offline after the first load using a service worker. Phones can use it two ways:
1. On the same network, run `infrakit dashboard <dir> --host 0.0.0.0` and open `http://<your-computer-ip>:8000` (the server has no authentication, so use only on trusted networks), then *Add to Home Screen*.
2. Host the `web/` folder anywhere static and use **Open plan or state JSON** to view a file from your phone. Files are read locally in the browser.

Note: service workers need HTTPS or `localhost`; over a plain LAN address the page still works but won't be installable offline.

## Architecture

```
 tofu / terraform  <--  core.py (Infrakit class, dry-run, confirm gate, path allow-list)
                          ^            ^                 ^
                      cli.py     mcp_server.py        server.py
                (infrakit ...)   (stdio JSON-RPC)   (static PWA + /data/*.json)
                                                          |
                                      web/ (index.html, app.js, sw.js, manifest)
```

- `summary.py` condenses `show -json` output; `web/app.js` does the same in the browser.
- Plans/state are written to `<dir>/.infrakit/` (git-ignored).
- Safety: `apply`/`destroy` need an explicit confirmation everywhere; MCP paths must be inside `INFRAKIT_WORKDIR` (default: current directory) or this repo; no secrets are stored.

## MCP server

```bash
.venv/bin/infrakit-mcp        # or: python -m infrakit.mcp_server
```

Claude Desktop config example:

```json
{ "mcpServers": { "infrakit": { "command": "/path/to/Infrakit/.venv/bin/infrakit-mcp", "env": { "INFRAKIT_WORKDIR": "/path/to/your/infra" } } } }
```

## Replin (desktop and mobile plugins)

Package Infrakit with [Replin](https://github.com/spiderth0n/Replin) using the sample manifest in `replin/sample-manifest.json`:

```bash
replin convert replin/sample-manifest.json claude_desktop --out dist
replin convert replin/sample-manifest.json generic_mcp --out dist
replin convert replin/sample-manifest.json android_shell --out dist
replin convert replin/sample-manifest.json ios_shell --out dist
# or let Replin handshake with the live server:
replin convert "python -m infrakit.mcp_server" claude_desktop --out dist
```

(Run `replin convert --help` if your Replin version uses different target names.) Mobile plugins bundle the MCP bridge only; running tofu on a phone is not practical, so on mobile use the dashboard and point the bridge at a desktop or server running Infrakit.

## Project layout

```
modules/{static_site,vm_web,dns,postgres}/   reusable HCL modules
examples/{aws,docker-compose}/               example stacks
src/infrakit/                                CLI, core, MCP server, dashboard server
web/                                         PWA dashboard
replin/sample-manifest.json                  manifest for Replin
tests/                                       pytest (offline, mocked tofu)
.github/workflows/                           ci.yml (tests), terraform.yml (fmt/validate/plan)
```

## License and EULA

- [LICENSE](LICENSE): MIT, covers the source code.
- [EULA.md](EULA.md): terms for end users of packaged or hosted builds (for example plugins produced with Replin).
