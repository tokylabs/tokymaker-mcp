// Headless Blockly Arduino generator.
//
// Reads XML from stdin, writes generated C++ to stdout. On error, emits a
// JSON envelope {code, message} on stderr and exits 1.
//
// The Tokymaker Blockly fork ships as a Closure-compiled browser bundle
// split across multiple files. To get a working Arduino generator headless
// we load (in order) into a shared VM context:
//
//   1. blockly_compressed.js     — core Blockly + real goog.* runtime
//   2. msg/js/en.js              — Blockly.Msg.* translations
//   3. generators/arduino.js     — creates `Blockly.Arduino = new Blockly.Generator(...)`
//                                  + ORDER_* constants, init, finish, scrub_
//   4. blocks_compressed.js      — block constants used by some generators
//   5. arduino_compressed.js     — per-block Arduino generator functions
//
// We can't `import()` these files because they're not ES modules and they
// declare `var Blockly = ...` etc. at top level — under ESM that var stays
// module-local. We use Node's `vm` module to evaluate them in a shared
// sandbox that we treat as `window`/`globalThis`, so the top-level `var`
// declarations attach to the sandbox.

import { readFileSync, existsSync } from "node:fs";
import { resolve, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { DOMParser as XmldomDOMParser, XMLSerializer as XmldomXMLSerializer } from "@xmldom/xmldom";

const __dirname = dirname(fileURLToPath(import.meta.url));

function die(code, message) {
  process.stderr.write(JSON.stringify({ code, message }) + "\n");
  process.exit(1);
}

function readStdin() {
  return new Promise((resolveRead, rejectRead) => {
    let data = "";
    process.stdin.setEncoding("utf-8");
    process.stdin.on("data", (chunk) => (data += chunk));
    process.stdin.on("end", () => resolveRead(data));
    process.stdin.on("error", rejectRead);
  });
}

function resolveBlocklyRoot() {
  const envRoot = process.env.TOKYMAKER_BLOCKLY_ROOT || process.env.BLOCKLY_PATH;
  if (envRoot && existsSync(join(envRoot, "blockly_compressed.js"))) {
    return envRoot;
  }
  // 1) Bundled inside the wheel: the build step stages the 5 required files
  //    into <pkg>/generator/blockly_min/ (see scripts/build_wheel.sh). The
  //    node_wrapper lives one level below generator/, so blockly_min is "../".
  // 2) Otherwise walk up to a full `blockly/` checkout sitting beside the
  //    package in the KB root (editable / source layout).
  const candidates = [
    resolve(__dirname, "../blockly_min"),
    resolve(__dirname, "../../../../../blockly"),
    resolve(__dirname, "../../../../blockly"),
    resolve(__dirname, "../../../blockly"),
  ];
  for (const c of candidates) {
    if (existsSync(join(c, "blockly_compressed.js"))) return c;
  }
  return envRoot || null;
}

// Minimal hand-rolled browser shim. Blockly's compiled bundle pokes at
// `window`, `document`, `navigator`, and `XMLSerializer` on load. We
// don't need real DOM behaviour — Blockly only uses it when rendering a
// workspace UI. For workspaceToCode() we just need parsing + traversal.
function makeBrowserShim(context) {
  const noop = () => {};
  const fakeElement = () => ({
    style: {},
    setAttribute: noop,
    getAttribute: () => null,
    appendChild: (c) => c,
    removeChild: noop,
    insertBefore: (c) => c,
    addEventListener: noop,
    removeEventListener: noop,
    childNodes: [],
    children: [],
    classList: { add: noop, remove: noop, contains: () => false, toggle: noop },
    cloneNode: function () { return fakeElement(); },
    getElementsByTagName: () => [],
  });
  context.document = {
    getElementById: () => null,
    createElement: fakeElement,
    createElementNS: fakeElement,
    createTextNode: (t) => ({ nodeValue: t, textContent: t }),
    addEventListener: noop,
    removeEventListener: noop,
    body: fakeElement(),
    documentElement: fakeElement(),
    head: fakeElement(),
    querySelector: () => null,
    querySelectorAll: () => [],
    implementation: {
      createHTMLDocument: () => context.document,
    },
  };
  context.navigator = { userAgent: "node", platform: "linux", language: "en" };
  context.location = { href: "about:blank", protocol: "file:" };
  context.screen = { width: 1024, height: 768 };
  context.HTMLElement = function () {};
  context.Element = function () {};
  context.Node = function () {};
  context.Event = function () {};
  context.CustomEvent = function () {};
  context.SVGElement = function () {};
  context.XMLSerializer = XmldomXMLSerializer;
  context.setTimeout = setTimeout;
  context.clearTimeout = clearTimeout;
  context.setInterval = setInterval;
  context.clearInterval = clearInterval;
  context.console = console;

  // Blockly.Xml.textToDom calls `new DOMParser().parseFromString(xml, "text/xml")`
  // unconditionally, so we provide a real one. @xmldom/xmldom is a tiny pure-JS
  // implementation sufficient for Blockly's needs (it only walks the tree).
  context.DOMParser = XmldomDOMParser;
}

function loadIntoContext(context, filePath, label) {
  let src;
  try {
    src = readFileSync(filePath, "utf-8");
  } catch (err) {
    die("blockly_file_missing", `Cannot read ${label} at ${filePath}: ${err.message}`);
  }
  try {
    vm.runInContext(src, context, { filename: filePath });
  } catch (err) {
    die(
      "blockly_load_failed",
      `Failed loading ${label} (${filePath}): ${err && err.message ? err.message : String(err)}`,
    );
  }
}

async function main() {
  const blocklyRoot = resolveBlocklyRoot();
  if (!blocklyRoot) {
    die(
      "blockly_root_missing",
      "Could not locate the Tokymaker Blockly fork. Set TOKYMAKER_BLOCKLY_ROOT or BLOCKLY_PATH, " +
        "or place the `blockly/` checkout alongside the tokymaker-mcp package.",
    );
  }

  const xml = (await readStdin()).trim();
  if (!xml) {
    die("xml_parse_failed", "Empty XML on stdin.");
  }

  // Required files, in load order.
  const layers = [
    ["core", join(blocklyRoot, "blockly_compressed.js")],
    ["msg", join(blocklyRoot, "msg/js/en.js")],
    ["arduino-base", join(blocklyRoot, "generators/arduino.js")],
    ["blocks", join(blocklyRoot, "blocks_compressed.js")],
    ["arduino-generators", join(blocklyRoot, "arduino_compressed.js")],
  ];
  for (const [label, p] of layers) {
    if (!existsSync(p)) {
      die("blockly_file_missing", `Required ${label} file missing: ${p}`);
    }
  }

  // Shared sandbox. `window` aliases the sandbox itself so the bundle's
  // `goog.global = window` lookup attaches everything to our context.
  const sandbox = {};
  sandbox.global = sandbox;
  sandbox.globalThis = sandbox;
  sandbox.self = sandbox;
  sandbox.window = sandbox;
  makeBrowserShim(sandbox);
  vm.createContext(sandbox);

  // Some of the compressed bundle files start with a fresh `var goog={...}`
  // redeclaration (notably `arduino_compressed.js`: `var g_timerId,goog={provide:fn,require:fn};`).
  // When evaluated via vm.runInContext that top-level `var goog` REPLACES
  // the real goog runtime that `blockly_compressed.js` had established,
  // which then breaks Blockly's internal goog.* lookups during workspaceToCode
  // (manifesting as "Blockly.Arduino is undefined" or worse, silent ORDER_*
  // lookup failures). The redeclared goog is only there to satisfy the
  // `goog.provide`/`goog.require` calls inside the file itself — those are
  // no-ops in compiled bundles. So we save the real goog before each load
  // and restore it after. We also defensively check blocks_compressed.js
  // even though it currently doesn't redeclare goog.
  for (const [label, p] of layers) {
    const savedGoog = sandbox.goog;
    loadIntoContext(sandbox, p, label);
    if (savedGoog && sandbox.goog !== savedGoog) {
      // Merge any new entries the freshly-loaded file added (typically
      // nothing meaningful, just the stub provide/require), preferring the
      // saved real runtime for any collisions.
      const clobber = sandbox.goog;
      sandbox.goog = savedGoog;
      for (const k of Object.keys(clobber)) {
        if (!(k in savedGoog)) savedGoog[k] = clobber[k];
      }
    }
  }

  const Blockly = sandbox.Blockly;
  if (!Blockly) {
    die("blockly_load_failed", "Blockly global never appeared on sandbox after loading bundle.");
  }
  if (!Blockly.Arduino || typeof Blockly.Arduino.workspaceToCode !== "function") {
    die(
      "arduino_generator_missing",
      "Bundle loaded but Blockly.Arduino.workspaceToCode is missing — " +
        "check that generators/arduino.js and arduino_compressed.js were both loaded.",
    );
  }

  try {
    let dom;
    if (Blockly.utils && Blockly.utils.xml && typeof Blockly.utils.xml.textToDom === "function") {
      dom = Blockly.utils.xml.textToDom(xml);
    } else if (Blockly.Xml && typeof Blockly.Xml.textToDom === "function") {
      dom = Blockly.Xml.textToDom(xml);
    } else {
      die("blockly_api_missing", "No textToDom API on Blockly.");
    }

    const workspace = new Blockly.Workspace();
    if (!Blockly.Xml || typeof Blockly.Xml.domToWorkspace !== "function") {
      die("blockly_api_missing", "No domToWorkspace API on Blockly.");
    }
    Blockly.Xml.domToWorkspace(dom, workspace);

    const code = Blockly.Arduino.workspaceToCode(workspace);
    process.stdout.write(code, () => {
      // Blockly's bundle registers various timers/intervals during load
      // (animation frames, debouncers, etc.) that keep Node's event loop
      // alive indefinitely. Force exit once the output is fully flushed.
      process.exit(0);
    });
  } catch (err) {
    const msg = err && err.message ? err.message : String(err);
    const stack = err && err.stack ? err.stack : "";
    if (process.env.TOKYMAKER_DEBUG) {
      process.stderr.write(stack + "\n");
    }
    die("generator_failed", msg + (stack ? "\n--TRACE--\n" + stack.split("\n").slice(0, 8).join("\n") : ""));
  }
}

main().catch((err) => die("internal_error", err && err.message ? err.message : String(err)));
