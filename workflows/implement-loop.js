export const meta = {
  name: 'implement-loop',
  description: 'Build, review, gate and merge the tickets of one frontier; the gate script alone decides done (ADR 0009)',
}

// args: { repo, config, base, maxAttempts, tickets: [{ id, key, rules, name, removesTests? }] }
// base is the integration branch. This script has no shell: agents run every command, and none of them runs a
// verify command by hand. The gate script is run as the implementer skill's "Gate" section says.
const need = ['repo', 'config', 'base', 'maxAttempts', 'tickets']
if (!args || need.some(k => args[k] === undefined) || !Array.isArray(args.tickets) || !(args.maxAttempts >= 1)) {
  return { stopped: 'args must hold repo, config, base, maxAttempts (1 or more) and tickets; nothing ran' }
}
const { repo, config, base, maxAttempts } = args

const brief = t => `Brief: ticket ${t.key} (id ${t.id}), repo ${repo}, config root ${config}, base ${base}, rules ${t.rules}, name ${t.name}.`
const gateSchema = {
  type: 'object',
  required: ['verdict', 'result_file'],
  properties: {
    verdict: { enum: ['passed', 'failed', 'blocked'] },
    result_file: { type: 'string' },
    reason: { type: 'string' },
    escalation: { type: 'string' },
    unfixed: { type: 'array', items: { type: 'string' } },
  },
}
const strings = { type: 'array', items: { type: 'string' } }
const gateWords = 'Run the gate script as the `implementer` skill\'s "Gate" section says, change no file, and return its JSON as the schema asks: the verdict is the script\'s own.'

const build = (t, note) => agent(
  `Run the anvil:implementer skill (Skill tool) for this brief. ${brief(t)}${note ? ` Re-dispatch, same name. ${note}` : ''}`,
  { label: `build ${t.key}`, schema: { type: 'object', required: ['blocked'], properties: { blocked: { type: 'string' } } } },
)
const check = (t, note) => agent(
  `${brief(t)} Read branch ticket/${t.id}. ${gateWords}${note ? ` Also list in "unfixed" each of these findings that the branch does not fix: ${note}` : ''}`,
  { label: `gate ${t.key}`, schema: gateSchema },
)
const review = t => agent(
  `Run the code-review skill (Skill tool) on ticket/${t.id} since ${base}, with rules ${t.rules} and ticket ${t.key} as its spec, to the end. Never edit. Return only the findings that are hard rule violations or fail the ticket.`,
  { label: `review ${t.key}`, schema: { type: 'object', required: ['findings'], properties: { findings: strings } } },
)
const merge = t => agent(
  `${brief(t)} Merge ticket/${t.id} into ${base} as the "Merge" step of spec-mode.md in the \`implement\` skill says. Its gate run after the merge: ${gateWords}`,
  { label: `merge ${t.key}`, schema: gateSchema },
)
const marker = (t, on) => agent(
  on
    ? `Write ${repo}/.scratch/dispatch.json holding exactly ${JSON.stringify({ ticket: t.id, base, removes_tests: t.removesTests === true })} (create the folder). Change no other file.`
    : `Delete ${repo}/.scratch/dispatch.json. Change no other file.`,
  { label: `${on ? 'mark' : 'unmark'} ${t.key}` },
)

const outcomes = []
for (const t of args.tickets) {
  await marker(t, true)
  try {
    let note = null, finds = null, reviewed = false, gate = null, stop = null
    for (let round = 0; round <= maxAttempts && !stop; round++) {
      const built = await build(t, note)
      if (!built) { stop = 'implementer returned nothing'; break }
      if (built.blocked) { stop = `blocked: ${built.blocked}`; break }
      gate = await check(t, finds)
      if (!gate) { stop = 'gate agent returned nothing'; break }
      if (gate.verdict === 'blocked') { stop = `gate blocked: ${gate.escalation ?? gate.reason}`; break }
      const unfixed = gate.unfixed ?? []
      if (gate.verdict === 'failed' || unfixed.length) {
        note = unfixed.length ? `Fix: ${unfixed.join('; ')}` : `The gate failed; see ${gate.result_file}.`
        continue
      }
      if (reviewed) break
      const found = await review(t)
      reviewed = true
      if (!found) { stop = 'review returned nothing'; break }
      if (!found.findings.length) break
      finds = found.findings.join('; ')
      note = `Review findings: ${finds}`
    }
    if (!stop && !(gate && gate.verdict === 'passed' && reviewed)) stop = 'rounds used up before the gate passed and the review was clean'
    if (stop) { outcomes.push({ ticket: t.key, done: false, stop, gate: gate && gate.result_file }); continue }
    const merged = await merge(t)
    const done = !!merged && merged.verdict === 'passed'
    outcomes.push({ ticket: t.key, done, gate: merged && merged.result_file, stop: done ? undefined : 'merge or its gate did not pass' })
  } finally {
    await marker(t, false)
  }
}
return outcomes
