'use strict';
const fs = require('node:fs');
const path = require('node:path');

// Stat one path. A missing path is a signature entry, not an error.
async function statEntry(p) {
  try {
    const st = await fs.promises.stat(p);
    return {
      line: p + '|' + (st.isDirectory() ? 'd' : 'f') + '|' + st.mtimeMs + '|' + st.size,
      isDir: st.isDirectory(),
    };
  } catch (err) {
    if (err && err.code === 'ENOENT') return { line: p + '|missing', isDir: false };
    throw err;
  }
}

// How many times a directory is re-read when its name list changes while its entries are being stat'd.
const SNAPSHOT_READ_ATTEMPTS = 3;

// Stat the direct entries of one directory as a single snapshot: read the names, stat each one, then
// read the names again. If the name list changed during the stats, read and stat again, up to
// SNAPSHOT_READ_ATTEMPTS, then accept the last result.
async function snapshotDirectoryLines(src) {
  let lines = [];
  for (let attempt = 1; attempt <= SNAPSHOT_READ_ATTEMPTS; attempt++) {
    const dirBefore = (await statEntry(src)).line;
    const before = (await fs.promises.readdir(src)).sort();
    lines = [dirBefore];
    for (const name of before) {
      lines.push((await statEntry(path.join(src, name))).line);
    }
    const after = (await fs.promises.readdir(src)).sort();
    const dirAfter = (await statEntry(src)).line;
    const sameNames = before.length === after.length && before.every((name, i) => name === after[i]);
    if (sameNames && dirBefore === dirAfter) return lines;
  }
  return lines;
}

// Signature over every source plus the direct entries of any source directory.
async function computeSignature(sources) {
  const statPromises = sources.map(src => statEntry(src));
  const entries = await Promise.all(statPromises);
  const lines = [];
  for (let i = 0; i < sources.length; i++) {
    const src = sources[i];
    const entry = entries[i];
    if (entry.isDir) {
      lines.push(...(await snapshotDirectoryLines(src)));
    } else {
      lines.push(entry.line);
    }
  }
  return lines.join('\n');
}

function createPresetsCache({ sources = [], load }) {
  if (typeof load !== 'function') throw new TypeError('createPresetsCache: load must be a function');

  let cached = null; // { signature, value } of the last successful build
  let inFlight = null; // { signature, promise } of the build currently running

  async function get() {
    const signature = await computeSignature(sources);
    if (cached && cached.signature === signature) return cached.value;
    if (inFlight && inFlight.signature === signature) return inFlight.promise;

    const build = (async () => {
      await null; // let inFlight be assigned before the build body runs
      try {
        const value = await load();
        cached = { signature, value };
        return value;
      } catch (err) {
        if (cached) return cached.value; // keep serving the last good value
        throw err;
      } finally {
        if (inFlight && inFlight.promise === build) inFlight = null;
      }
    })();

    inFlight = { signature, promise: build };
    return build;
  }

  return { get };
}

module.exports = { createPresetsCache };
