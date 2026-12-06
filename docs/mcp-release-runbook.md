# MCP Release Runbook

Refreshing MCP Registry listings after a release. The GitHub Releases and build
artifacts publish automatically on a `v*` tag; the **crates.io / npm publish** and
the **MCP Registry publish** are the steps that need attention.

## Why the MCP Registry publish fails

The MCP Registry validates that the package version declared in `server.json`
**already exists on crates.io (cargo) or npm** before it will list a server.
Two things break this:

1. **Ordering race** — `publish-mcp-registry` used to run in parallel with the
   package publish. FIXED on `main` for ctxpane, logcut, mcpspy, sessvault,
   treecut: `publish-mcp-registry` now `needs:` `publish-crates-io`.
   (The tag commit still has the old file; see "Re-running" below.)
2. **Missing credentials / timing** — the package publish itself must succeed first:
   - Rust repos: `CARGO_REGISTRY_TOKEN` secret was empty → `cargo publish` failed
     with "please provide a non-empty token". FIXED: crates published from a local
     `cargo publish` (token in `~/.cargo/credentials.toml`).
   - flashport (Go): migrated to per-platform `.mcpb` bundles; the Release workflow
     builds/attaches them and publishes the registry listing (no npm involved).

---

## A. Rust repos: ctxpane, logcut, mcpspy, sessvault, treecut

### A1. Add the crates.io token (one-time per repo)
1. crates.io → Account Settings → API Tokens → create a token with
   `publish-new` + `publish-update` scope.
2. Repo → Settings → Secrets and variables → Actions → New repository secret:
   - Name: `CARGO_REGISTRY_TOKEN`
   - Value: the token.
3. Repeat for each of the 5 repos.

### A2. Publish the crate + register
The `v*` tags are already cut (releases exist). Re-run the failed jobs so
`publish-crates-io` runs (now with the token), then `publish-mcp-registry`:

```bash
# find the Release run for the tag, then:
gh run rerun <release-run-id> --failed      # runs publish-crates-io, then mcp-registry
# if mcp-registry still 404s on a crates.io indexing delay, run it again:
gh run rerun <release-run-id> --failed
```

> Note: a re-run uses the workflow file from the **tag commit** (old ordering).
> That is fine — once crates.io has the version, the registry publish succeeds on
> retry regardless of ordering. The ordering fix on `main` prevents the race for
> future releases.

### A3. Verify
```bash
curl -s "https://registry.modelcontextprotocol.io/v0/servers?search=io.github.bigwalkdoe/<repo>&_=$(date +%s%N)" \
  | python -c "import sys,json;d=json.load(sys.stdin);print(d['servers'][0]['server']['version'] if d['servers'] else 'NOT LISTED')"
```

---

## B. flashport-mcp (Go + MCPB bundles)

History: an earlier attempt registered an npm package, but the repo migrated to
per-platform `.mcpb` bundles (`server.json` now uses `registryType: "mcpb"` with
`fileSha256` per bundle). The Release workflow builds the bundles, attaches them
to the GitHub release, regenerates `server.json`, and publishes to the registry.
No npm publish is involved.

### B1. Release
Cut a `v*` tag (the mcpb workflow runs automatically). v0.1.5 released cleanly:
goreleaser ✓, mcpb ✓, mcp-registry ✓.

### B2. Verify
```bash
gh release view v0.1.5 --json assets -q '.assets[].name' | grep mcpb
curl -s "https://registry.modelcontextprotocol.io/v0/servers?search=io.github.bigwalkdoe/flashport-mcp&version=0.1.5&_=$(date +%s%N)" \
  | python -c "import sys,json;d=json.load(sys.stdin);print(d['servers'][0]['server']['version'] if d['servers'] else 'NOT LISTED')"
```

---

## C. Glama listings (manual — needs your Glama login)

For each of the 7 repos (ctxpane, flashport-mcp, logcut, mcpspy, sessvault,
treecut, spectre-mcp):
1. Glama → Admin → Dockerfile: trigger a container build.
2. Glama → Admin → Releases: publish the release.
3. Docs/listings refresh from the repo README + `glama.json`.

## D. Status snapshot (last run)

| Repo | GitHub release | crates.io / npm | MCP Registry |
|------|----------------|-----------------|--------------|
| spectre-mcp | 0.3.0 ✓ | PyPI 0.3.0 ✓ | **0.3.0 ✓** |
| ctxpane | v0.1.2 ✓ | crates.io 0.1.2 ✓ | **0.1.2 ✓** |
| logcut | v0.3.2 ✓ | crates.io 0.3.2 ✓ | **0.3.2 ✓** |
| mcpspy | v0.2.5 ✓ | crates.io 0.2.5 ✓ | **0.2.5 ✓** |
| sessvault | v0.1.3 ✓ | crates.io 0.1.3 ✓ | **0.1.3 ✓** |
| treecut | v0.4.6 ✓ | crates.io 0.4.6 ✓ | **0.4.6 ✓** |
| flashport-mcp | v0.1.5 ✓ | MCPB bundles ✓ | **0.1.5 ✓** |

> The 5 Rust crates were published to crates.io from a local `cargo publish`
> (token in `~/.cargo/credentials.toml`), then the `publish-mcp-registry` job was
> re-run per repo (`gh run rerun <run-id> --job <mcp-registry-job-id>`). The MCP
> Registry search list lags (cached); verify with the `&version=` query param.