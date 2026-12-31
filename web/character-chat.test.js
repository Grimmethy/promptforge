// web/character-chat.js payload and send logic. node --test web/character-chat.test.js
const test = require('node:test');
const assert = require('node:assert');
const { characterToChatPayload, sendCharacterToChat } = require('./character-chat.js');

const CHAR = {
  source: 'preset', name: 'Mira Vale',
  outfit: { gender: 'female', genre: 'fantasy', subgenre: 'knight', key: 'plate_armour' },
  colors: { base: 'crimson', contrast: 'gold', detail: 'black' },
  expression: 'determined', weight: 1, text: 'scarred veteran', condition: 'wounded',
};

test('payload contains name, outfit, colours, expression and text', () => {
  const p = characterToChatPayload(CHAR);
  assert.strictEqual(p.ok, true);
  for (const v of ['Mira Vale', 'plate_armour', 'crimson', 'gold', 'determined', 'scarred veteran']) {
    assert.ok(p.message.includes(v), v);
  }
});

test('empty name returns ok:false', () => {
  const p = characterToChatPayload({ ...CHAR, name: '   ' });
  assert.strictEqual(p.ok, false);
  assert.ok(p.reason);
});

test('a stub sender is called once with the message', () => {
  const calls = [];
  const r = sendCharacterToChat(CHAR, m => calls.push(m));
  assert.strictEqual(r.ok, true);
  assert.strictEqual(calls.length, 1);
  assert.ok(calls[0].includes('Mira Vale'));
});

test('missing sender returns the no-destination result without throwing', () => {
  const r = sendCharacterToChat(CHAR, null);
  assert.deepStrictEqual(r, { ok: false, reason: 'no chat destination configured' });
});

test('nameless character is not sent even with a sender', () => {
  const calls = [];
  const r = sendCharacterToChat({ ...CHAR, name: '' }, m => calls.push(m));
  assert.strictEqual(r.ok, false);
  assert.strictEqual(calls.length, 0);
});
