#!/usr/bin/env node
/** Register through the plugin importer before starting a fresh DSH instance. */
import { parseArgs } from "node:util";
import { mkdir, open, readFile, rm } from "node:fs/promises";
import { resolve, join, dirname } from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { execFile } from "node:child_process";

const { values } = parseArgs({
  options: {
    "data-dir": { type: "string" },
    models: { type: "string" },
    "plugin-root": { type: "string" },
    python: { type: "string", default: "python3" },
  },
});
if (!values["data-dir"] || !values.models) {
  throw Error(
    "Usage: node register.mjs --data-dir FRESH_STRATA_DATA_DIR --models RECOVERED_ASSET_FOLDER [--plugin-root INSTALLED_PLUGIN] [--python STRATA_PYTHON]",
  );
}
const here = dirname(fileURLToPath(import.meta.url));
const plugin = resolve(values["plugin-root"] || join(here, "../.."));
const root = resolve(values["data-dir"]);
const manifest = JSON.parse(await readFile(join(here, "import.json"), "utf8"));
const { importConfig } = await import(
  pathToFileURL(join(plugin, "lib/config-transfer.js"))
);
const { Store } = await import(pathToFileURL(join(plugin, "lib/store.js")));
await mkdir(root, { recursive: true, mode: 0o700 });
const lock = join(root, ".gyro-restore.lock");
const handle = await open(lock, "wx", 0o600);
try {
  const store = new Store(root);
  // This is an offline bootstrap command, not an editor for a running instance.
  // Refusing nonempty registries avoids overwriting concurrent/user profiles.
  if ((await store.read("profiles", [])).length) {
    throw Error(
      "Registry is not empty; use DSH's authenticated Import config UI instead. No profile changed.",
    );
  }
  const service = {
    root,
    profiles: [],
    changed() {},
    store: {
      async write(name, value) {
        if ((await store.read("profiles", [])).length)
          throw Error("Registry changed during restore; refusing to overwrite");
        return store.write(name, value);
      },
    },
  };
  const execute = promisify(execFile);
  const result = await importConfig(
    service,
    manifest,
    resolve(values.models),
    undefined,
    (message) => process.stderr.write(message + "\n"),
    async (paths) => {
      const output = await execute(
        values.python,
        [
          join(plugin, "python/scanner.py"),
          dirname(paths[0]),
          "--files",
          ...paths,
        ],
        { maxBuffer: 8 * 1024 * 1024 },
      );
      return JSON.parse(output.stdout);
    },
  );
  console.log(
    JSON.stringify({
      registered: true,
      ...result,
      dataDir: root,
      context: 262144,
      kv: "FP16/FP16",
      mtp: "separate, spec 2",
      vision: "off",
      serverStarted: false,
    }),
  );
} finally {
  await handle.close();
  await rm(lock);
}
