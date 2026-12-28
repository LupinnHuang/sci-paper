'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { workbook, topics, markdown } = require('./sci.cjs');
const lib = workbook();

test('all workbook sources have distinct IDs and use HTTPS', () => {
  assert.equal(new Set(lib.DB.map(row => row[0])).size, 68);
  assert.equal(lib.DB.length, 68);
  for (const row of lib.DB) {
    for (const url of [row[7], row[9]].filter(Boolean)) {
      assert.equal(new URL(url).protocol, 'https:');
    }
  }
});

test('all topics and journal profiles respect the requested sections', () => {
  assert.equal(topics.length, lib.routes.length);
  assert.equal(topics.length, 7);
  for (const i of topics.keys()) {
    assert.equal(lib.sentences(i).length, 7);
    for (const journal of Object.keys(lib.journal)) {
      for (let mask = 0; mask < 16; mask++) {
        const [tips, si, model, theory] = [1, 2, 4, 8].map(k => !!(mask & k));
        const pages = lib.pages(i, journal, tips, si, model, theory);
        const text = markdown(pages);
        const tex = lib.latex(pages);
        assert.equal(pages.length, 6 + Number(model) + Number(si));
        assert.equal(pages.flat().filter(([tag]) => tag === 'table').length, si ? 3 : 2);
        assert.equal(text.includes('## Theoretical basis'), theory);
        assert.equal(text.includes('# Supporting Information'), si);
        assert.equal(text.includes('## Introduction'), journal !== 'AC');
        if (!tips) assert.doesNotMatch(text + tex, /[\u3400-\u9fff]/);
        assert.match(tex, /\\end\{document\}/);
      }
    }
  }
});

test('default Word export matches the bundled file', () => {
  const expected = fs.readFileSync(path.join(__dirname, '..', 'assets', 'SCI论文写作模板.docx'));
  assert.deepEqual(Buffer.from(lib.word(lib.pages(0))), expected);
});
