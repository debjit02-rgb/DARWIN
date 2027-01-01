// Package the existing public recordings with the React build, without Django.
import { readFileSync, writeFileSync } from "node:fs";
const api = process.env.DARWIN_PUBLIC_API || "";
if (!/^https:\/\/[a-z0-9-]+\.vercel\.app$/.test(api)) {
  throw Error("Set DARWIN_PUBLIC_API to the HTTPS Vercel production origin without a path.");
}
const file = "ui/dist/index.html";
const page = readFileSync(file, "utf8");
const recorded = readFileSync("DARWIN.html", "utf8");
const data = recorded.match(/<script type="application\/json" id="recordings">(.+?)<\/script>/s)?.[1];
const payload = JSON.parse(data);
const marker = 'id="recordings">{}</script>';
if (!page.includes(marker) || !page.includes('<html lang="en">') ||
    !payload.demo || payload.runs?.length !== 6) throw Error("Incomplete public build");
const licenses = recorded.slice(recorded.lastIndexOf("<!--"));
if (!licenses.includes("React") && !licenses.includes("Meta Platforms")) throw Error("Missing license notice");
const output = page.replace(marker, () => 'id="recordings">' + data + '</script>')
  .replace('<html lang="en">', '<html lang="en" data-runtime="amplify" data-api="' + api + '">');
writeFileSync(file, output + "\n" + licenses);
