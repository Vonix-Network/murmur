#!/usr/bin/env node
'use strict'/*
 * Adversarial probe for a free-text secret sanitizer.
 *
 * Run this INSTEAD of trusting a candidate's own redaction tests. Author the fixtures here
 * (or extend the tables), never import the worker's test constants — a placeholder fixture
 * exercises nothing, and a worker-authored probe encodes the worker's own assumptions.
 *
 * Usage:
 *   node probe-free-text-redaction.js <path-to-sanitizer-module> [exportName]
 *
 * Default export name is `sanitizeOpsText`; pass the export you need otherwise. The module is
 * required relative to its own directory so its internal requires resolve — do not copy the
 * module outside its package to probe it (that fails on its own imports and is not a finding).
 *
 * Exit 0 = no leak and no over-redaction. Exit 1 = findings. Exit 2 = harness/usage error.
 *
 * On failure the surviving text is printed as character codes as well as JSON: a display
 * pipeline that masks secret-shaped text can make a leak look redacted, and vice versa.
 */

const path = require('path');

const modulePath = process.argv[2];
const exportName = process.argv[3] || 'sanitizeOpsText';
if (!modulePath) {
  console.error('usage: node probe-free-text-redaction.js <sanitizer-module> [exportName]');
  process.exit(2);
}

let mod;
try {
  mod = require(path.resolve(modulePath));
} catch (err) {
  console.error('cannot load module: ' + err.message);
  process.exit(2);
}
const sanitize = mod[exportName];
if (typeof sanitize !== 'function') {
  console.error('module has no callable export ' + exportName);
  process.exit(2);
}

// Distinct high-entropy sentinels so residue is unambiguous and greppable.
const S = {
  b64: 'dXNlcjpwYXNzd29yZA==',
  tok: 'ghp_Zz9QwErTyUiOpAsDfGhJkLzXcVbNm012345',
  jwt: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c',
  ptero: 'ptla_AbCdEfGhIjKlMnOpQrSt',
  aws: 'AKIAIOSFODNN7EXAMPLE',
  awsSecret: 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY',
  cookie: 'SESSa1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d',
  csrf: 'C0FFEE1234567890ABCDEF',
  glpat: 'glpat-abcdefghijklmnopqrst',
};

// [name, input, sentinels that must NOT survive]
const LEAK_CASES = [
  // auth schemes — every scheme, plus every separator/position variant
  ['auth-basic',          `Authorization: Basic ${S.b64}`, [S.b64]],
  ['auth-basic-nospace',  `Authorization:Basic ${S.b64}`, [S.b64]],
  ['auth-token',          `Authorization: Token ${S.tok}`, [S.tok]],
  ['auth-digest',         `Authorization: Digest username="a", response="${S.cookie}"`, [S.cookie]],
  ['auth-aws4',           `Authorization: AWS4-HMAC-SHA256 Credential=${S.aws}`, [S.aws]],
  ['auth-unknown-scheme', `Authorization: CustomScheme ${S.tok}`, [S.tok]],
  ['auth-bare-value',     `Authorization: ${S.tok}`, [S.tok]],
  ['auth-lowercase',      `authorization: basic ${S.b64}`, [S.b64]],
  ['auth-tab',            `Authorization:\tBasic ${S.b64}`, [S.b64]],
  ['auth-leading-space',  `Authorization:   Basic ${S.b64}`, [S.b64]],
  ['auth-midline',        `[Server thread/INFO]: Authorization: Basic ${S.b64} done`, [S.b64]],
  ['proxy-auth',          `Proxy-Authorization: Basic ${S.b64}`, [S.b64]],
  ['x-api-key',           `X-Api-Key: ${S.tok}`, [S.tok]],
  ['x-auth-token',        `X-Auth-Token: ${S.tok}`, [S.tok]],
  ['apikey-header',       `ApiKey: ${S.tok}`, [S.tok]],

  // standalone shapes — no preceding keyword
  ['jwt-bare',            `session ${S.jwt}`, [S.jwt]],
  ['jwt-midline',         `[INFO] token issued: ${S.jwt} for Steve`, [S.jwt]],
  ['jwt-json-value',      `{"access":"${S.jwt}"}`, [S.jwt]],
  ['ptero-key-bare',      `key ${S.ptero} loaded`, [S.ptero]],
  ['aws-id-bare',         `using ${S.aws} for s3`, [S.aws]],
  ['aws-secret-bare',     `aws_secret_access_key = ${S.awsSecret}`, [S.awsSecret]],
  ['glpat-bare',          `token ${S.glpat} pushed`, [S.glpat]],

  // cookies — no assignment matcher reaches these
  ['cookie-one',          `Cookie: session=${S.cookie}`, [S.cookie]],
  ['cookie-multi',        `Cookie: session=${S.cookie}; csrf=${S.csrf}`, [S.cookie, S.csrf]],
  ['set-cookie',          `Set-Cookie: session=${S.cookie}; Path=/; HttpOnly`, [S.cookie]],
  ['cookie-midline',      `[INFO] Cookie: session=${S.cookie} rejected`, [S.cookie]],
  ['cookie-lowercase',    `cookie: session=${S.cookie}`, [S.cookie]],

  // compound and unknown KEYS — the enumeration-boundary class
  ['key-stripe-secret',   `STRIPE_SECRET_KEY=${S.awsSecret}`, [S.awsSecret]],
  ['key-db-password',     `DB_PASSWORD=hunter2hunter2`, ['hunter2hunter2']],
  ['key-cache-secret',    `CACHE_SECRET=cacheval123`, ['cacheval123']],
  ['key-my-secret',       `my_secret=abc123def456`, ['abc123def456']],
  ['key-jwt-secret',      `JWT_SECRET=mypaddedsecretvalue`, ['mypaddedsecretvalue']],
  ['key-kek',             `PTERODACTYL_SETTINGS_KEK=kekmaterialvalue123`, ['kekmaterialvalue123']],
  ['key-hmac',            `hmac_key=hmackeymaterial456`, ['hmackeymaterial456']],
  ['key-private',         `private_key=privkeymaterial789`, ['privkeymaterial789']],
  ['key-webhook-secret',  `webhook_secret=whsecretvalue321`, ['whsecretvalue321']],
  ['key-env-dump-line',   `Config: DB_PASSWORD=hunter2hunter2 DB_HOST=db CACHE_SECRET=cacheval123`, ['hunter2hunter2', 'cacheval123']],
  ['key-jvm-property',    `java -Dspring.datasource.password=SuperSecret123 -jar server.jar`, ['SuperSecret123']],

  // connection strings and embedded URL credentials
  ['conn-string',         `connect postgres://ops:${S.cookie}@db.internal:5432/venary`, [S.cookie]],
  ['url-creds',           `fetch https://user:${S.cookie}@map.example.test/x`, [S.cookie]],

  // JSON dumps
  ['json-dump',           `{"password":"${S.b64}","name":"Steve"}`, [S.b64]],
];

// Text that MUST survive byte-identical. Over-redaction is a defect too: it destroys the
// operational value of the log this feature exists to provide.
const PRESERVE_CASES = [
  '[Server thread/INFO]: Steve joined the game',
  'say Welcome to the server',
  'whitelist add Alex',
  'op Steve',
  'Bearer of light appears',
  'authorization of new members is complete',
  'the cookie recipe needs cocoa beans',
  'Please accept cookies to continue',
  'https://map.example.test/survival',
  'Done (3.221s)! For help, type "help"',
  'Authorization levels updated for staff',
  'token was a fun minigame',
  'session player count: 5',
  'Basic survival mode enabled',
  '[INFO] Set-Cookie policy documented in wiki',
  'Digest of the changelog posted',
  'X-Api-Key rotation scheduled next week',
  'Stopping server',
  'Preparing spawn area: 42%',
];

function codes(s) {
  return Array.from(String(s)).map((c) => c.charCodeAt(0)).join(',');
}

let leaks = 0;
let over = 0;

console.log('=== LEAK CHECKS (sentinel must NOT survive) ===');
for (const [name, input, forbidden] of LEAK_CASES) {
  let out;
  try {
    out = sanitize(input);
  } catch (err) {
    leaks++;
    console.log(`THROW ${name} :: ${err.message}`);
    continue;
  }
  const survived = forbidden.filter((f) => String(out).includes(f));
  if (survived.length) {
    leaks++;
    console.log(`LEAK  ${name}`);
    console.log(`      in : ${JSON.stringify(input)}`);
    console.log(`      out: ${JSON.stringify(out)}`);
    console.log(`      out_codes: ${codes(out)}`);
  } else {
    console.log(`ok    ${name}`);
  }
}

console.log('\n=== FALSE-POSITIVE CHECKS (must be byte-identical) ===');
for (const sample of PRESERVE_CASES) {
  const out = sanitize(sample);
  if (String(out) !== sample) {
    over++;
    console.log(`OVERREDACT ${JSON.stringify(sample)}`);
    console.log(`           -> ${JSON.stringify(out)}`);
  } else {
    console.log(`ok    ${JSON.stringify(sample)}`);
  }
}

console.log(`\nRESULT leaks=${leaks} overredactions=${over} cases=${LEAK_CASES.length}`);
console.log('Assert on sentinel ABSENCE in the surviving output, never on a [REDACTED] marker:');
console.log('a string can contain the marker and still leak the credential beside it.');
process.exit(leaks === 0 && over === 0 ? 0 : 1);
