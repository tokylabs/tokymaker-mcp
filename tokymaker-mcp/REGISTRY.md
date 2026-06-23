# MCP Registry Listings (Phase 2 — Discovery)

Discovery is distribution: AIs and users *find* MCP servers through registries.
This repo ships the manifests; submit them once the PyPI package is published
(the registries verify the package exists).

**Prerequisite:** `tokymaker-mcp` published to PyPI (`make wheel` → `twine upload`).

## Manifests in this repo
| File | Registry | Format |
|---|---|---|
| `server.json` | Official MCP registry (`modelcontextprotocol/registry`) | server.schema.json |
| `smithery.yaml` | Smithery (smithery.ai) | startCommand (stdio) |

Both launch the server with `uvx tokymaker-mcp serve` — zero config for the
authoring/compile/knowledge tools. (Real-hardware BLE flashing additionally
needs the macOS `.app`; that's documented in the README, not installable via a
registry.)

## Where to submit
- [ ] **Official MCP registry** — publish via the `mcp-publisher` CLI against
      `server.json` (https://github.com/modelcontextprotocol/registry). Requires
      proving ownership of the `com.tokylabs` namespace (DNS/GitHub auth).
- [ ] **Smithery** — connect the repo at https://smithery.ai/new; it reads
      `smithery.yaml`.
- [ ] **mcp.so** — submit the repo at https://mcp.so/submit.
- [ ] **Glama** — https://glama.ai/mcp/servers (auto-indexes public repos).
- [ ] **Cursor MCP directory** — https://cursor.directory/mcp (submit form).

## Namespace note
`server.json` uses `com.tokylabs/tokymaker-mcp`. The official registry verifies
you control `tokylabs.com` (DNS TXT record) or the hosting org. If that's not
yet set up, an alternative is the repo-derived namespace
`io.gitlab.eduardotokylabs/tokymaker-mcp`. Decide before submitting.

## Open decisions
- [ ] Confirm the PyPI package name `tokymaker-mcp` (publish first).
- [ ] Namespace: `com.tokylabs/*` (needs DNS proof) vs repo-derived.
- [ ] A short tagline + an icon/logo URL (most registries display these).
