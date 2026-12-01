const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('storytoon/web/app.js', 'utf8');
const block = source.slice(source.indexOf('  async function startBreakdown('), source.indexOf('  // ------------------------------------------------------------------ Kho assets'));
const elements = new Map();
const $ = id => {
  if (!elements.has(id)) elements.set(id, { value: '', textContent: '', handlers: {}, addEventListener(event, fn) { this.handlers[event] = fn; } });
  return elements.get(id);
};
const calls = [], jobs = [];
const state = { project: 'demo', jobs: {}, starting: false, scriptSaved: 'old' };
vm.runInNewContext(block, {
  S: state, $, P: () => '/api/projects/demo', toast() {},
  busy: async (_button, fn) => fn(),
  api: async (...args) => { calls.push(args); return { job: 'job-1' }; },
  watchBreakdown: id => jobs.push(id),
});
(async () => {
  const input = $('#script-text');
  input.value = 'edited';
  for (const event of ['input', 'change', 'blur']) await input.handlers[event]?.();
  assert.equal(calls.length, 0, 'Editing or leaving the input must not save or create scenes');
  const save = $('#script-save');
  await save.handlers.click({ currentTarget: save });
  assert.deepEqual(calls.map(c => [c[0], c[1], c[2].text]), [['PUT', '/api/projects/demo/script', 'edited']]);
  assert.equal(jobs.length, 0, 'Saving must not start scene generation');
  assert.equal(state.scriptSaved, 'edited');
  input.value = 'new scenes';
  const breakdown = $('#script-break');
  await breakdown.handlers.click({ currentTarget: breakdown });
  assert.deepEqual(calls.map(c => [c[0], c[1], c[2].text]), [
    ['PUT', '/api/projects/demo/script', 'edited'],
    ['POST', '/api/projects/demo/breakdown', 'new scenes'],
  ]);
  assert.deepEqual(jobs, ['job-1']);
  console.log('PASS: editing/blur does nothing; Save only saves; Update starts scenes on click.');
})().catch(error => { console.error(error); process.exitCode = 1; });
