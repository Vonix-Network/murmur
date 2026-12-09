#!/usr/bin/env node
/**
 * player_probe.js — headless player + clientbound-packet counter for a
 * dedicated Minecraft server, used to prove an effect actually reaches clients.
 *
 * Why: a green boot, a successful command reply, and persisted player state all
 * pass on a mod that renders nothing, because effect APIs have client-only
 * variants that are empty stubs on a dedicated server. Counting the packet is
 * the only proof.
 *
 * Setup (once, in a scratch dir):
 *   npm init -y && npm install mineflayer
 *
 * Server properties required: online-mode=false
 * Keep the bot alive, or a mob kills it mid-window and the truncated reading
 * looks like a zero:
 *   difficulty peaceful ; gamerule doMobSpawning false ; time set noon
 * A permission-gated command needs the bot opped first:
 *   op <username>
 *
 * Usage:
 *   HOST=127.0.0.1 PORT=25599 USER=TrailProbe VERSION=1.21.1 \
 *   ON_CMD="/ptrails set supporter" OFF_CMD="/ptrails off" \
 *   PACKET=world_particles node player_probe.js
 *
 * Exit code 0 = the under-test window differed from the baseline.
 * Exit code 2 = no difference; run the positive control before blaming the mod.
 */

const mineflayer = require('mineflayer')

const HOST = process.env.HOST || '127.0.0.1'
const PORT = parseInt(process.env.PORT || '25599', 10)
const USER = process.env.USER_NAME || process.env.USER || 'ProbeBot'
const VERSION = process.env.VERSION || '1.21.1'
const PACKET = process.env.PACKET || 'world_particles'
const ON_CMD = process.env.ON_CMD || ''
const OFF_CMD = process.env.OFF_CMD || ''
const MOVE = process.env.MOVE !== 'false'
const WIN_MS = parseInt(process.env.WIN_MS || '6000', 10)

const bot = mineflayer.createBot({
  host: HOST, port: PORT, username: USER, version: VERSION, auth: 'offline',
})

let counts = {}
let measuring = false

bot._client.on('packet', (data, meta) => {
  if (measuring && meta.name === PACKET) counts[PACKET] = (counts[PACKET] || 0) + 1
})

const log = (...a) => console.log(...a)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function measure(label) {
  counts = {}
  measuring = true
  if (MOVE) bot.setControlState('forward', true)
  const t0 = Date.now()
  await sleep(WIN_MS)
  if (MOVE) bot.setControlState('forward', false)
  measuring = false
  const n = counts[PACKET] || 0
  log(`${label}: ${PACKET}=${n} over ${((Date.now() - t0) / 1000).toFixed(1)}s`)
  return n
}

bot.on('spawn', async () => {
  log('SPAWNED at', bot.entity.position.toString())
  try {
    await sleep(3000) // let the join sequence settle

    if (OFF_CMD) { bot.chat(OFF_CMD); await sleep(2000) }
    const baseline = await measure('BASELINE (feature off)')

    if (ON_CMD) { bot.chat(ON_CMD); await sleep(2000) }
    const test = await measure('UNDER TEST (feature on)')

    log('---')
    log(`baseline=${baseline} test=${test}`)
    if (test > baseline) {
      log('RESULT: PASS - effect measured above baseline')
      bot.quit(); process.exit(0)
    }
    log('RESULT: INCONCLUSIVE - no difference.')
    log('Before blaming the mod, run the positive control on the same player:')
    log(`  execute at ${USER} run particle minecraft:flame ~ ~1 ~ 1 1 1 0.1 50`)
    log('If the control does NOT arrive, the harness/decoder is wrong, not the feature.')
    bot.quit(); process.exit(2)
  } catch (e) {
    log('PROBE ERROR', e.message)
    bot.quit(); process.exit(1)
  }
})

bot.on('message', (m) => { const t = m.toString(); if (t.trim()) log('[CHAT]', t) })
bot.on('error', (e) => log('ERROR', e.message))
bot.on('kicked', (r) => log('KICKED', r))
bot.on('end', (r) => log('END', r))

setTimeout(() => { log('TIMEOUT'); bot.quit(); process.exit(1) }, 180000)
