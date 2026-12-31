// SPDX-License-Identifier: GPL-3.0-only
// Run the generated installer with Web Crypto, fake downloads and no MIDI ports.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash, webcrypto } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runInNewContext } from "node:vm";

const raw = Buffer.alloc(1024, 0x7d);
[..."FM-1_901"].forEach((c, i) => { raw[i * 48 + 47] = c.charCodeAt(0) + i + 1; });
raw.write("FELUCCA-LOADER-1");
const dir = mkdtempSync(join(tmpdir(), "fm1-pages-"));
let script;
try {
  const pkg = join(dir, "test.fwsc"), site = join(dir, "site");
  writeFileSync(pkg, raw);
  execFileSync("python3", ["tools/make_pages.py", pkg, "test", site]);
  assert.deepEqual(readFileSync(join(site, "firmware/x0x-test.fwsc")), raw);
  const page = readFileSync(join(site, "install/index.html"), "utf8");
  script = page.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
} finally {
  rmSync(dir, { recursive: true, force: true });
}
const metadata = script.match(/const meta = (.*);/)[1];
const meta = JSON.parse(metadata);
assert.equal(meta.sha256, createHash("sha256").update(raw).digest("hex"));

async function check(label, bytes, expected, fields = meta, crypto = webcrypto) {
  let requests = 0, finish;
  const ready = new Promise(resolve => { finish = resolve; });
  const elements = {};
  const document = {
    documentElement: {}, querySelectorAll: () => [],
    getElementById(id) {
      return elements[id] ??= {
        disabled: true,
        addEventListener(type, fn) { this[type] = fn; },
        set textContent(value) { if (value && ["status", "alert"].includes(id)) finish(id); },
      };
    },
  };
  runInNewContext(script.replace(metadata, JSON.stringify(fields)), {
    document, crypto, performance, window: { addEventListener() {} },
    fetch: async () => ({ ok: true, arrayBuffer: async () => Uint8Array.from(bytes).buffer }),
    navigator: { async requestMIDIAccess() { requests++; throw new Error("mock"); } },
  });
  assert.equal(await ready, expected ? "status" : "alert", label);
  assert.equal(elements.go.disabled, !expected, label);
  assert.equal(requests, 0, label);
  elements.go.click(); // Call the listener even when disabled.
  assert.equal(requests, expected ? 1 : 0, label);
  console.log("ok   " + label);
}

const altered = Buffer.from(raw);
altered[1000] ^= 1; // Keep the original product markers.
await check("valid package", raw, true);
await check("changed payload", altered, false);
await check("short download", raw.subarray(0, 50), false);
await check("wrong product", raw, false, { ...meta, product: "FM-1_902" });
for (const sha256 of [undefined, null, "xyz", [meta.sha256], "0".repeat(64)]) {
  await check("invalid or mismatched digest: " + JSON.stringify(sha256), raw, false, { ...meta, sha256 });
}
await check("Web Crypto unavailable", raw, false, meta, {});
