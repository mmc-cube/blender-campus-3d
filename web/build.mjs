// A self-contained file:// viewer. Draco is an exchange format, not a browser dependency.
import { build } from "esbuild";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import { createHash } from "node:crypto";

const root = dirname(fileURLToPath(import.meta.url));
const out = resolve(process.argv[2] || resolve(root, "../build"));
const layout = resolve(process.argv[3] || resolve(root, "../examples/wuxi/campus_layout.json"));
const read = (path, encoding = "utf8") => readFile(resolve(root, path), encoding);
const source = (await read(layout)).replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
const digest = createHash("sha256").update(source).digest("hex");
const plan = JSON.parse(source);
const bundle = await build({
  entryPoints: [resolve(root, "viewer.js")], bundle: true, write: false, minify: true,
  target: "es2020", legalComments: "inline",
});
const previews = resolve(out, "renders/previews");
const gallery = {};
for (const view of plan.views || []) {
  if (!view.feature || !/^[\p{L}\p{N}_]+$/u.test(view.name)) continue;
  gallery[view.name] = await read(resolve(previews, view.name + ".jpg"), "base64");
}
const maps = {};
for (const name of ["grass_ground", "concrete_pavement_02", "clean_asphalt", "granite_tile_03", "sky"]) {
  maps[name] = await read("../skills/blender-campus-3d/assets/" + name + ".jpg", "base64");
}
async function readModel(name) {
  const model = await readFile(resolve(out, "models", name));
  const doc = JSON.parse(model.toString("utf8", 20, 20 + model.readUInt32LE(12)));
  if (doc.extensionsUsed?.includes("KHR_draco_mesh_compression")) {
    throw Error("Use plain GLB for the viewer. Rebuild with --plain-glb.");
  }
  if (!doc.nodes.some(n => n.extras?.layout_sha256 === digest)) {
    throw Error(name + " was not built from this layout. Rerun build_campus.py before packing.");
  }
  const ids = new Set(doc.nodes.filter(n => n.mesh !== undefined).map(n => n.extras?.campus_id).filter(Boolean));
  if (ids.size !== plan.buildings.length || plan.buildings.some(b => !ids.has(b.id))) {
    throw Error(name + " and layout do not match");
  }
  return model;
}
const assets = { layout: plan, gallery, licenses: [await read("node_modules/three/LICENSE"), await read("FFLATE-LICENSE.txt")] };
const massing = await readModel("massing.glb");
// Both files work on their own. The full file can retry the same tiny model even if copied alone.
const template = (await read("viewer.html"))
  .replace("<!--SCRIPT-->", () => bundle.outputFiles[0].text.replace(/<\/script/gi, "<\\/script"))
  .replace("<!--LITE-->", () => massing.toString("base64"))
  .replace("MAP_IMAGE", await read(resolve(previews, "map.jpg"), "base64"))
  .replace("COVER_IMAGE", await read(resolve(previews, "cover.jpg"), "base64"));
async function pack(name, model, data) {
  const html = template
    .replace("<!--MODEL-->", () => model)
    .replace("<!--DATA-->", () => JSON.stringify(data).replaceAll("<", "\\u003c"));
  await writeFile(resolve(out, name), html);
  console.log("Offline viewer:", resolve(out, name));
}
const model = await readModel("campus.glb");
await pack("lite.html", "", assets);
await pack("index.html", gzipSync(model, { level: 6 }).toString("base64"), {
  ...assets, maps, canopy: await read("../skills/blender-campus-3d/assets/canopy.webp", "base64"),
});
if (plan.portfolio === "wuxi") {
  const portfolio = await read("portfolio.html");
  // Never publish a gallery with dangling links if the example's camera list was edited.
  const names = new Set(plan.views.map(v => v.name));
  for (const [, name] of portfolio.matchAll(/href="renders\/detail_(\w+)\.png"/g)) {
    if (!names.has(name)) throw Error("Missing view " + name + ". Remove portfolio: wuxi for a custom layout.");
  }
  await writeFile(resolve(out, "00_作品导览.html"), portfolio);
}
