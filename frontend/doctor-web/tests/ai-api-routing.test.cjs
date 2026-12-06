const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

function loadAiApi(environment) {
  const calls = [];
  const api = Object.fromEntries(['get', 'post', 'upload'].map(method => [method, async (...args) => {
    calls.push({ method, path: args[0] });
    return { data: {} };
  }]));
  const source = fs.readFileSync(path.join(__dirname, '../src/lib/ai-api.ts'), 'utf8');
  const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText;
  const module = { exports: {} };
  vm.runInNewContext(js, { module, exports: module.exports, require: () => ({ api }), process: { env: environment }, Blob, FormData });
  return { ai: module.exports.aiApi, calls };
}

for (const [name, env, prefix] of [
  ['gateway mặc định', {}, ''],
  ['AI URL được cấu hình', { NEXT_PUBLIC_AI_API_URL: 'https://ai.example.test' }, 'https://ai.example.test'],
]) {
  test(name, async () => {
    const { ai, calls } = loadAiApi(env);
    await ai.getClinicalSuggestions('consultation');
    await ai.sendClinicalChat('consultation', 'question');
    await ai.getInteractionById('interaction');
    await ai.processVoiceToFields(new Blob(['test'], { type: 'audio/wav' }));
    await ai.processTextToFields('text');
    assert.deepEqual(calls.map(x => x.path), [
      `${prefix}/api/ai/clinical-suggestions`, `${prefix}/api/ai/clinical-chat`,
      `${prefix}/api/ai/interactions/interaction`, `${prefix}/api/ai/voice-to-clinical-fields`,
      `${prefix}/api/ai/text-to-clinical-fields`,
    ]);
  });
}
