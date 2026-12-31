// Character -> chat hand-off helpers. No network here: the caller injects the sender.
// Tests: node --test web/character-chat.test.js

function characterToChatPayload(c) {
  const name = String((c && c.name) || '').trim();
  if (!name) return { ok: false, reason: 'character has no name' };
  const o = (c.outfit && typeof c.outfit === 'object') ? c.outfit : {};
  const col = (c.colors && typeof c.colors === 'object') ? c.colors : {};
  const outfit = ['gender', 'genre', 'subgenre', 'key'].map(k => o[k]).filter(Boolean).join(' > ');
  const colours = ['base', 'contrast', 'detail'].filter(k => col[k]).map(k => k + ': ' + col[k]).join(', ');
  const lines = [
    'Character: ' + name,
    'Source: ' + (c.source || ''),
    'Outfit: ' + (outfit || '(none)'),
    'Clothing colours: ' + (colours || '(none)'),
    'Expression: ' + (c.expression || ''),
    'Weight: ' + (c.weight == null ? '' : String(c.weight)),
    'Condition: ' + (c.condition || '(none)'),
    'Text: ' + (c.text || '(none)'),
  ];
  return { ok: true, message: lines.join('\n') };
}

function sendCharacterToChat(c, send) {
  const p = characterToChatPayload(c);
  if (!p.ok) return p;
  if (typeof send !== 'function') return { ok: false, reason: 'no chat destination configured' };
  send(p.message);
  return { ok: true };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { characterToChatPayload, sendCharacterToChat };
}
