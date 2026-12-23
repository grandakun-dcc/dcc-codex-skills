# Photoshop MCP

## Architecture

Use the standalone `photoshop` MCP entry. The built Node.js server runs
`photoshop-mcp-imt/dist/index.js` over stdio. Windows uses Photoshop COM.
The npm package name remains `dcc-mcp-photoshop`. Keep one active entry.
The optional UXP panel supports operations that require UXP.

## Start and diagnose

1. Check the registered Node executable and compiled entry point. Follow
   the installed repository's build instructions if either is missing.
2. Check that Photoshop is running. Preserve existing sessions and documents.
3. With the compact facade enabled, use `ps_catalog` for operation discovery
   and `ps_skill` for workflow guidance. Tool discovery by itself only
   confirms that the MCP server responded.
4. If a UXP-only operation fails, check the matching panel in Photoshop.
   Do not reinstall the panel or change permissions for a connectivity test.

## Read-only verification

Call `ps_get_state` and then `ps_get_layers` with the intended document
active. Verify its name, dimensions and layer tree before reporting a live
document connection. If no document is open, report that document-level
verification is pending. Never create or edit a document as a connectivity test.

If an edit loses its response, inspect the document before retrying.
Preserve existing sessions and close only processes started for the test.
