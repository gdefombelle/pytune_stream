// Run with Node >= 23.6 against a patched Studio checkout.
import assert from 'node:assert/strict'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const source = resolve(process.argv[2], 'src/lib/DiagPanel/services/diagAudioAssistant.ts')
const { speakPlayNote, speakDiagIntroMessage, speakNoteMismatch, speakStopAndRelease } =
  await import(pathToFileURL(source).href)
const failed = { speak: async () => { throw Error('simulated outage') } }
const spoken = []
await speakNoteMismatch(failed, true, 'fr', 'C4', 'D4', false)
console.log('PASS visual-only mismatch')
globalThis.window = { speechSynthesis: {
  getVoices: () => [{ lang: 'fr-FR', localService: true }, { lang: 'en-US', localService: false }],
  speak: msg => spoken.push(msg)
} }
globalThis.SpeechSynthesisUtterance = class { constructor(text) { this.text = text } }
await speakPlayNote(failed, true, 69, 'fr')
assert.equal(spoken[0].text, 'Jouez La 4.')
assert.equal(spoken[0].lang, 'fr-FR')
console.log('PASS device voice')
await speakDiagIntroMessage(failed, true, 'en')
await speakPlayNote(failed, false, 69, 'fr')
assert.equal(spoken.length, 1)
console.log('PASS disabled or no local voice')
window.speechSynthesis.speak = () => { throw Error('device audio blocked') }
await speakStopAndRelease(failed, true, 'fr')
console.log('PASS device unavailable')
