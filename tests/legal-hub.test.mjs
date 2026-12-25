import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { generate } from '../legal-generate.mjs';

const dist = new URL('../dist/', import.meta.url);
const read = (path) => readFileSync(new URL(path, dist), 'utf8');
const manifestText = readFileSync(new URL('../legal-documents.json', import.meta.url), 'utf8');
const { documents, websiteNotice, archives } = JSON.parse(manifestText);
const html = read('legal/index.html');
const legalUrl = 'https://timeheld.app/legal/';
const links = (source) => [...source.matchAll(/<a\b[^>]*href="([^"]+)"/g)].map(([, href]) => href);

test('legal hub is an indexable, standalone page with the legal-page look', () => {
  assert.match(html, /^<!doctype html>\n<html lang="en">/);
  assert.deepEqual(html.match(/<title\b[^>]*>[^<]*<\/title>/g), ['<title>Legal — Timeheld</title>']);
  assert.deepEqual(html.match(/<main\b[^>]*>/g), ['<main id="main">']);
  assert.deepEqual(html.match(/<h1\b[^>]*>[^<]*<\/h1>/g), ['<h1>Legal</h1>']);
  assert.ok(html.includes(`<link rel="canonical" href="${legalUrl}">`));
  assert.ok(html.includes(`<meta property="og:url" content="${legalUrl}">`));
  assert.match(html, /<meta property="og:title" content="Legal — Timeheld">/);
  assert.match(html, /<meta property="og:description" content="[^"]+">/);
  assert.match(html, /<meta property="og:type" content="website">/);
  assert.match(html, /<link rel="icon" type="image\/png" href="\/assets\/favicon\.png">/);
  assert.match(html, /<link rel="preload" href="\/assets\/fonts\/inter-latin-basic\.woff2" as="font"/);
  assert.doesNotMatch(html, /noindex|http-equiv="refresh"|<(?:script|iframe|form)\b|rel="stylesheet"/i);
  assert.deepEqual(html.match(/https?:\/\/[^"\s<>]+/g), [legalUrl, legalUrl]);
  assert.doesNotMatch(html, /(?:src|href)="\/\/|url\(\s*["']?\/\//i);

  const style = html.match(/<style>([\s\S]*?)<\/style>/)?.[1] ?? '';
  assert.match(style, /background: #000;/);
  assert.match(style, /font-family: "Inter", -apple-system/);
  assert.match(style, /url\("\/assets\/fonts\/inter-latin-basic\.woff2"\)/);
  assert.match(style, /max-width: 720px/);
  assert.match(style, /a:focus-visible \{ outline: 2px solid #1ed760;/);
  assert.match(style, /\.site-legal a \{[^}]*min-height: 44px;/);
  assert.match(html, /<a class="policy-logo" href="\/"><img src="\/assets\/wordmark-light\.svg"[^>]* alt="Timeheld"><\/a>/);
});

test('legal hub uses the shared footer and lists all documents at their permanent URLs', () => {
  const footer = html.match(/<footer\b[^>]*>[\s\S]*?<\/footer>/g);
  assert.equal(footer?.length, 1);
  assert.deepEqual(footer, read('privacy/website/index.html').match(/<footer\b[^>]*>[\s\S]*?<\/footer>/g));
  assert.equal(links(footer[0])[0], '/legal/');

  const main = html.match(/<main id="main">([\s\S]*?)<\/main>/)?.[1] ?? '';
  assert.deepEqual(links(main), [
    '/', '/privacy/', '/terms/', '/privacy/website/', '/fr/privacy/', '/fr/terms/',
    'mailto:support@timeheld.app',
  ]);
  assert.doesNotMatch(html, /Previous versions/i);
  assert.doesNotMatch(html, /privacy\/archive/);
  assert.ok(!links(footer[0]).some((href) => href.includes('/privacy/archive')));
  assert.deepEqual(archives.map(({ url }) => url), [
    '/privacy/archive/2026-10-31/',
    '/privacy/archive/2026-12-06/Timeheld-Privacy-Policy-v2.0-FINAL.pdf',
    '/terms/archive/2026-12-06/Timeheld-Terms-of-Use-v1.0-FINAL.pdf',
    '/fr/privacy/archive/2026-12-06/Timeheld-Politique-de-confidentialite-v2.0-FINAL.pdf',
    '/fr/terms/archive/2026-12-06/Timeheld-Conditions-d-utilisation-v1.0-FINAL.pdf',
  ]);
  // Archives stay recorded in the manifest but are not listed on the hub.
  for (const { url } of archives) assert.ok(!links(html).includes(url), url);
  assert.doesNotMatch(html, /archive\//);
  assert.match(main, /<a href="mailto:support@timeheld\.app">support@timeheld\.app<\/a>/);
  assert.match(main, /<h2>English<\/h2>/);
  assert.match(main, /<h2 lang="fr-CA">Français<\/h2>/);

  const entries = [...main.matchAll(/<li>([\s\S]*?)<\/li>/g)].map(([, entry]) => entry);
  for (const document of [...documents, websiteNotice]) {
    const url = document.permanentUrl ?? document.url;
    const entry = entries.find(entry => links(entry).includes(url));
    const language = document.lang === 'fr-CA' ? ' lang="fr-CA" hreflang="fr-CA"' : '';
    assert.ok(entry?.includes(`<a href="${url}"${language}>`), url);
    assert.ok(entry.includes(`v${document.version}, effective ${document.effectiveDate}`), url);
    if (document.pdf) assert.ok(!main.includes(document.pdf), document.pdf);
  }
});

test('every redirect destination is a file under dist', () => {
  for (const line of read('_redirects').trimEnd().split('\n')) {
    const [, destination, status] = line.split(/\s+/);
    assert.equal(status, '302', line);
    assert.match(destination, /^\/(?!\/)/);
    const target = new URL(destination.slice(1), dist);
    assert.ok(target.href.startsWith(dist.href) && statSync(target).isFile(), destination);
  }
});

function generationFixture(t) {
  const root = mkdtempSync(fileURLToPath(new URL('./.legal-generate-', import.meta.url)));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  writeFileSync(join(root, 'legal-documents.json'), manifestText);
  for (const { permanentUrl } of documents) {
    const page = `${permanentUrl.slice(1)}index.html`;
    const destination = join(root, 'dist', page);
    mkdirSync(dirname(destination), { recursive: true });
    writeFileSync(destination, read(page));
  }
  return root;
}

test('the checked-in redirects and hub match an idempotent generation', (t) => {
  const root = generationFixture(t);
  const pages = ['_redirects', 'legal/index.html', ...documents.map(({ permanentUrl }) => `${permanentUrl.slice(1)}index.html`)];
  for (let run = 0; run < 2; run++) {
    generate(root);
    for (const page of pages) {
      assert.equal(readFileSync(join(root, 'dist', page), 'utf8'), read(page), page);
    }
  }
});

test('a new PDF path updates only the three wrapper URLs', (t) => {
  const root = generationFixture(t);
  const manifest = JSON.parse(manifestText);
  const document = manifest.documents.find(({ permanentUrl }) => permanentUrl === '/fr/privacy/');
  const oldPdf = document.pdf;
  document.pdf = '/fr/privacy/Timeheld-Politique-de-confidentialite-v2.1-FINAL.pdf';
  writeFileSync(join(root, 'legal-documents.json'), JSON.stringify(manifest));
  const wrapper = join(root, 'dist', document.permanentUrl, 'index.html');
  const original = readFileSync(wrapper, 'utf8').replace('</main>', `<p>${oldPdf}</p>\n</main>`);
  writeFileSync(wrapper, original);

  generate(root);

  const expected = original
    .replace(`0; url=${oldPdf}"`, `0; url=${document.pdf}"`)
    .replace(`href="https://timeheld.app${oldPdf}"`, `href="https://timeheld.app${document.pdf}"`)
    .replace(`href="${oldPdf}"`, `href="${document.pdf}"`);
  assert.equal(readFileSync(wrapper, 'utf8'), expected);
});
