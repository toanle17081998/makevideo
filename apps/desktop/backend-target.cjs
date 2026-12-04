const fs = require("node:fs");
const path = require("node:path");

function canonical(value) {
  const resolved = fs.existsSync(value) ? fs.realpathSync(value) : path.resolve(value);
  return process.platform === "win32" ? resolved.toLowerCase() : resolved;
}

function matchesBackend(info, root, workspace) {
  return Boolean(info.root && info.workspace &&
    canonical(info.root) === canonical(root) &&
    canonical(info.workspace) === canonical(workspace));
}

module.exports = { matchesBackend };
