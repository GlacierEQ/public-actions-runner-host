const { spawn } = require("node:child_process");
const { lstat } = require("node:fs/promises");
const { basename, join } = require("node:path");
const { setTimeout: delay } = require("node:timers/promises");

async function download(directory, name) {
  const child = spawn(process.execPath, [
    join(process.env.GITHUB_WORKSPACE, ".relay-download-action", "dist", "index.js"),
  ], {
    env: { ...process.env, "INPUT_NAME": name, "INPUT_PATH": directory, "INPUT_MERGE-MULTIPLE": "false" },
    stdio: "ignore",
    timeout: 60_000,
  });
  return new Promise((resolve) => {
    child.on("error", () => resolve(false));
    child.on("close", (code) => resolve(code === 0));
  });
}

async function main() {
  const directory = process.env.INPUT_DIRECTORY;
  const name = process.env.INPUT_NAME;
  const filename = process.env.INPUT_FILENAME;
  if (!directory || !name || !filename || basename(filename) !== filename) {
    throw new Error("Invalid relay artifact input");
  }
  const deadline = Date.now() + 9 * 60_000;
  while (Date.now() < deadline) {
    if (await download(directory, name)) {
      const file = await lstat(join(directory, filename)).catch(() => null);
      if (file?.isFile() && file.size > 0) return;
    }
    await delay(5_000);
  }
  throw new Error("Relay artifact did not arrive for this workflow attempt");
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
