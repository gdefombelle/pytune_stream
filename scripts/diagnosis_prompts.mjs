// Run with Node >= 23.6 (native TypeScript). Read the exact Studio prompts.
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { writeFileSync } from 'node:fs'

const root = resolve(process.argv[2], 'src/lib')
const load = name => import(pathToFileURL(resolve(root, name)).href)
const audio = await load('DiagPanel/services/diagAudioAssistant.ts')
const { DIAGNOSIS_MODES } = await load('components/DiagnosisTypeCard/config/diagnosisModes.ts')
const prompts = []
const player = { speak({ text, lang, key, voice, category }) {
  prompts.push({ text, lang, key, voice, category })
} }
for (const lang of ['fr', 'en']) {
  for (let midi = 21; midi <= 108; midi++) {
    await audio.speakPlayNote(player, true, midi, lang)
  }
  await audio.speakStopAndRelease(player, true, lang)
  for (const mode of DIAGNOSIS_MODES) {
    await audio.speakDiagIntroMessage(player, true, lang, mode)
    await audio.speakDiagnosisModeSelected(player, true, mode, lang)
  }
}
if (new Set(prompts.map(p => p.key)).size !== prompts.length) throw Error('Duplicate prompt')
writeFileSync(new URL('../app/diagnosis_prompts.json', import.meta.url),
  '[\n' + prompts.map(p => '  ' + JSON.stringify(p)).join(',\n') + '\n]\n')
