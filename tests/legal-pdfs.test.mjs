import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const dist = new URL('../dist/', import.meta.url);
const read = (path) => readFileSync(new URL(path.slice(1), dist), 'utf8');
const documents = [
  {
    route: '/privacy/',
    filename: 'Timeheld-Privacy-Policy-v2.2.pdf',
    sha256: '75df6c1cf56efcf63eb355239bc42cf717097c4f80b849844b4da10b8c333e67',
    title: 'Timeheld Privacy Policy (PDF)',
    lang: 'en',
    translation: '/fr/privacy/',
    sibling: '/terms/',
  },
  {
    route: '/terms/',
    filename: 'Timeheld-Terms-of-Use-v1.2.pdf',
    sha256: '7c4eca12407db1561b0d62a979e7cb489929470c42bb6ca728f94a4af1bf5072',
    title: 'Timeheld Terms of Use (PDF)',
    lang: 'en',
    translation: '/fr/terms/',
    sibling: '/privacy/',
  },
  {
    route: '/fr/privacy/',
    filename: 'Timeheld-Politique-de-confidentialite-v2.2.pdf',
    sha256: '379e5c078c4a3779e7b5101fa7180aa5653b7d460095d71d13500013c9656a48',
    title: 'Politique de confidentialité de Timeheld (PDF)',
    lang: 'fr-CA',
    translation: '/privacy/',
    sibling: '/fr/terms/',
  },
  {
    route: '/fr/terms/',
    filename: 'Timeheld-Conditions-d-utilisation-v1.2.pdf',
    sha256: '84b51811b183800771fbfbae1383dff768037f73722f71f30c6d870bc3548bc2',
    title: "Conditions d'utilisation de Timeheld (PDF)",
    lang: 'fr-CA',
    translation: '/terms/',
    sibling: '/fr/privacy/',
  },
];
const LEGAL_FOOTER = '<footer class="site-legal"><a href="/legal/">Legal</a> '
  + '<a href="/privacy/">Privacy Policy</a> '
  + '<a href="/terms/">Terms of Use</a> '
  + '<a href="/fr/privacy/" lang="fr-CA" hreflang="fr-CA">Politique de confidentialité</a> '
  + "<a href=\"/fr/terms/\" lang=\"fr-CA\" hreflang=\"fr-CA\">Conditions d'utilisation</a> "
  + '<a href="/privacy/website/">Website privacy</a></footer>';

for (const { route, filename, sha256, title, lang, translation, sibling } of documents) {
  const pdfPath = route + filename;
  test(`${route} serves the exact approved PDF bytes`, () => {
    const pdf = readFileSync(new URL(pdfPath.slice(1), dist));
    assert.equal(pdf.subarray(0, 4).toString('ascii'), '%PDF');
    assert.equal(createHash('sha256').update(pdf).digest('hex'), sha256);
  });

  test(`${route} has a localized static fallback to its PDF`, () => {
    const html = read(`${route}index.html`);
    assert.ok(html.startsWith(`<!doctype html>\n<html lang="${lang}">`));
    assert.deepEqual(html.match(/<title\b[^>]*>[^<]*<\/title>/gi), [`<title>${title} — Timeheld</title>`]);
    assert.deepEqual(html.match(/<meta\b[^>]*http-equiv="refresh"[^>]*>/gi), [
      `<meta http-equiv="refresh" content="0; url=${pdfPath}">`,
    ]);
    assert.deepEqual(html.match(/<link\b[^>]*rel="canonical"[^>]*>/gi), [
      `<link rel="canonical" href="https://timeheld.app${pdfPath}">`,
    ]);
    assert.doesNotMatch(html, /<script\b/i);

    const mains = [...html.matchAll(/<main\b[^>]*>([\s\S]*?)<\/main>/gi)];
    assert.equal(mains.length, 1);
    const main = mains[0][1];
    assert.match(main, /<a class="policy-logo" href="\/"><img src="\/assets\/wordmark-light\.svg"[^>]* alt="Timeheld"><\/a>/);
    const openPdf = lang === 'en' ? 'open the PDF' : 'ouvrez le PDF';
    const translatedLang = lang === 'en' ? 'fr-CA' : 'en';
    assert.ok(main.includes(`<a href="${pdfPath}">${openPdf}</a>`));
    assert.ok(main.includes(`<a href="${translation}" lang="${translatedLang}" hreflang="${translatedLang}">`));
    assert.deepEqual([...main.matchAll(/<a\b[^>]*href="([^"]*)"/g)].map(([, href]) => href), [
      '/', pdfPath, translation, sibling,
    ]);
  });
}

test('Cloudflare redirects each legal URL to the approved PDF with a 302', () => {
  const redirects = documents.flatMap(({ route, filename }) => [
    `${route.slice(0, -1)} ${route}${filename} 302`,
    `${route} ${route}${filename} 302`,
  ]);
  assert.equal(read('/_redirects'), redirects.join('\n') + '\n');
});

test('legal pages share the exact legal footer', () => {
  const pages = [
    '/legal/index.html',
    '/privacy/website/index.html',
    '/privacy/archive/2026-10-31/index.html',
    ...documents.map(({ route }) => `${route}index.html`),
  ];
  for (const page of pages) {
    const html = read(page);
    assert.deepEqual(html.match(/<footer\b[^>]*>[\s\S]*?<\/footer>/gi), [LEGAL_FOOTER], page);
    assert.match(html, /\.site-legal a \{[^}]*min-height: 44px;/, page);
  }
});

test('marketing homepage uses the full-site footer with a legal nav', () => {
  const html = read('/index.html');
  const footer = html.match(/<footer\b[^>]*>[\s\S]*?<\/footer>/gi);
  assert.equal(footer?.length, 1);
  assert.match(footer[0], /footer-legal/);
  assert.match(footer[0], /href="\/legal\/"/);
  assert.match(footer[0], /href="\/privacy\/"/);
  assert.match(footer[0], /href="\/terms\/"/);
  assert.match(footer[0], /href="\/privacy\/website\/"/);
  assert.doesNotMatch(footer[0], /site-legal/);
});
