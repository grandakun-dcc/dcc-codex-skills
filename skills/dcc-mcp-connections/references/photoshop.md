# Photoshop MCP

## Architecture

- `dcc-mcp-photoshop` is a Python MCP adapter that communicates through the
  adobepy broker with a UXP bridge running inside Photoshop.
- The default gateway endpoint is `http://127.0.0.1:9765/mcp`; the default
  adobepy broker endpoint is `http://127.0.0.1:47391`.
- The gateway aggregates registered DCCs and routes a tool call through the
  capability index. A registered adapter, listening broker, or filesystem bridge
  link does not prove that a real Photoshop session can execute a call.
- Photoshop domain skills are shipped with the adapter and loaded lazily through
  MCP meta-tools. Do not copy their `tools.yaml` definitions into this skill.

Follow the installed adapter's canonical lifecycle and version-specific
documentation. Do not create an ad-hoc UXP debug-plugin link or copy bridge files
as a substitute for installation and verification.

## Start or Diagnose

1. Use `dcc-mcp-cli doctor` to inspect the shared CLI and gateway when that entry
   point is installed.
2. Follow the adapter's documented install or repair path. Review
   `dcc-mcp-photoshop install --json --dry-run` before a mutation when the
   adapter-owned lifecycle is applicable.
3. Start Photoshop normally and load the installed UXP bridge. Keep one matching
   Photoshop session connected.
4. Run `dcc-mcp-cli list` and
   `dcc-mcp-cli wait-ready --dcc-type photoshop` when using the shared CLI.
5. Run `dcc-mcp-photoshop verify --json` and require
   `verify.directly_usable == true` before claiming the bridge is usable.

Do not treat a successful package install, broker `/health` response, copied
plugin directory, mock broker, or release metadata as host verification. Never
put the adobepy token in command arguments, logs, tool output, or repository
files.

## Handshake

1. Run the adapter's verification command and require a directly usable result.
2. Call `dcc_capability_manifest` with `loaded_only: false` to inspect the
   available Photoshop skills.
3. Call `load_skill` for the smallest relevant skill, normally
   `photoshop-document` for a first read.
4. Call `list_documents`, then `get_document_info` when a document is open and
   its identity matters.

The verification result proves the bridge and broker chain. The document call
proves that the expected live Photoshop instance responds through the MCP tool
surface.

## Troubleshooting

- Broker unreachable on `47391`: inspect the installed adobepy runtime and its
  authenticated broker process.
- Broker reachable but no usable session: confirm the matching Photoshop process
  loaded the installed UXP bridge, then follow the adapter's repair lifecycle.
- Gateway lists Photoshop but verification fails: the adapter is registered but
  the host is not directly usable; report the failure rather than falling back to
  mock data or raw scripts.
- Tool missing after loading a skill: inspect the capability manifest and the
  loaded skill set instead of inventing a tool name.
- If a mutating call loses transport, inspect the document and request state
  before retrying; the Photoshop-side action may already have completed.

Do not test connectivity with destructive document edits, arbitrary batchPlay,
or script execution.

## Cleanup

Stop only the gateway, adapter, broker, or Photoshop process started for the
task. Preserve pre-existing Photoshop documents, installed bridge files, user
configuration, and task-independent processes. Remove only task-owned probes and
temporary logs.
