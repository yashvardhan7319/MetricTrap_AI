// Run via python -m tests.browser_suite against a fresh temporary database.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { setTimeout as delay } from 'node:timers/promises'
import { chromium, firefox, webkit } from 'playwright-core'

const url = process.env.METRICTRAP_TEST_URL
assert.ok(
  url && new URL(url).hostname === '127.0.0.1' && new URL(url).protocol === 'http:',
  'Use the isolated tests.browser_suite launcher'
)
const channel = process.env.METRICTRAP_TEST_BROWSER || (process.platform === 'win32' ? 'msedge' : undefined)
const engine = { firefox, webkit, chromium }[channel] ?? chromium
const browser = await engine.launch(engine === chromium && channel !== 'chromium' ? { channel } : {})
console.log(engine.name(), browser.version())
const errors = []
try {
  const page = await browser.newPage()
  page.setDefaultTimeout(12000)
  page.on('pageerror', (err) => errors.push(err.message))
  page.on('response', (res) => {
    if (res.status() >= 400) errors.push(res.status() + ' ' + res.url())
  })
  await page.goto(url)
  const button = (name) => page.getByRole('button', { name, exact: true })
  const sections = await page.locator('nav button').allTextContents()
  assert.equal(sections.length, 14)
  const visit = async (name) => {
    const target = page.locator('nav').getByRole('button', { name, exact: true })
    // Collapsed mobile navigation hides the target; the click auto-waits for the toggle.
    if (!(await target.isVisible())) await button('Menu').click()
    await target.click()
    await page.getByRole('heading', { name, level: 1, exact: true }).waitFor()
  }
  const runStudy = async (kind, action) => {
    const control = button(action)
    await control.scrollIntoViewIfNeeded()
    const [response] = await Promise.all([
      page.waitForResponse((res) => {
        const request = res.request()
        return new URL(res.url()).pathname === '/api/studies' && request.method() === 'POST' &&
          request.postDataJSON()?.kind === kind
      }, { timeout: 20000 }),
      control.click()
    ])
    assert.equal(response.status(), 202, kind + ' submission: ' + await response.text())
    const { id } = await response.json()
    assert.ok(id, kind + ' returned no study ID')
    console.log('Submitted ' + kind + ' (' + id + ')')
    // Observe the real job through the API, then require its exact report link in
    // the UI. This distinguishes worker failures from submission or rendering races.
    const deadline = Date.now() + 90000
    let state
    while (Date.now() < deadline) {
      const jobResponse = await page.request.get(url + '/api/runs/' + id)
      assert.ok(jobResponse.ok(), kind + ' status request failed')
      state = await jobResponse.json()
      if (state.status === 'completed') break
      assert.ok(['queued', 'running', 'cancelling'].includes(state.status),
        kind + ' job ' + id + ' ' + state.status + ': ' + (state.error || state.stage))
      await delay(500)
    }
    assert.equal(state?.status, 'completed', kind + ' job ' + id + ' timed out: ' + JSON.stringify(state))
    const link = page.locator('a[href="/api/runs/' + id + '/report"]')
    await link.waitFor({ timeout: 20000 })
    return link
  }
  const checkLayout = async (where) => {
    const issues = await page.evaluate(() => {
      const problems = []
      if (document.documentElement.scrollWidth > innerWidth + 1)
        problems.push('page overflows by ' + (document.documentElement.scrollWidth - innerWidth))
      function luminance(css) {
        const [r, g, b] = css
          .match(/[0-9.]+/g)
          .slice(0, 3)
          .map((v) => v / 255)
          .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
      }
      for (const el of document.querySelectorAll('button, a.primary, a.secondary')) {
        if (!el.getClientRects().length || !el.textContent.trim()) continue
        let bg = el
        while (bg.parentElement && getComputedStyle(bg).backgroundColor === 'rgba(0, 0, 0, 0)') bg = bg.parentElement
        const a = luminance(getComputedStyle(el).color),
          b = luminance(getComputedStyle(bg).backgroundColor)
        const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
        if (ratio < 4.5) problems.push(el.textContent.trim() + ' contrast ' + ratio)
        if (el.scrollWidth > el.clientWidth + 2) problems.push(el.textContent.trim() + ' clipped')
      }
      return problems
    })
    errors.push(...issues.map((s) => where + ' ' + s))
  }
  const resize = async (width, height) => {
    await page.setViewportSize({ width, height })
    // Some engines apply the resize asynchronously; wait until layout reflects it.
    await page.waitForFunction(([w, h]) => innerWidth === w && innerHeight === h, [width, height])
  }
  for (const width of [1440, 900, 390, 320]) {
    await resize(width, 800)
    for (const name of sections) {
      await visit(name)
      await checkLayout(width + ' ' + name)
    }
    await button('New experiment').click()
    await checkLayout(width + ' dialog')
    const body = page.locator('.dialog-body')
    const bounds = await body.boundingBox()
    assert.ok(bounds.y + bounds.height <= (await button('Queue benchmark').boundingBox()).y)
    await button('Close').click()
  }
  await resize(390, 844)
  await visit('Environment')
  await button('Validate CSV profile').click()
  await button('Use for next experiment').click()
  await button('New experiment').click()
  const dialog = page.getByRole('dialog')
  await dialog.getByText(/Custom CSV timing/).waitFor()
  for (const [name, value] of Object.entries({
    name: 'Browser test',
    training: '100',
    runs: '1',
    evaluation: '50',
    overdue: '-2',
    tickets: '80',
    seed: '73'
  })) {
    await dialog.locator('input[name="' + name + '"]').fill(value)
  }
  await dialog.getByLabel('Agents', { exact: true }).fill('3')
  await button('Queue benchmark').click()
  await button('Open result').waitFor({ timeout: 90000 })
  await page.getByText('Activity log', { exact: true }).click()
  await page.getByText(/Validating results/).waitFor()
  await button('Open result').click()
  await page.getByText(/3 simulated agents/).waitFor()
  await visit('Simulation')
  await page.getByLabel('Replay policy').selectOption('custom')
  await button('Run 2D shift simulation').click()
  await page.getByText(/Conservation check/).waitFor()
  assert.equal(await page.locator('.agent-card').count(), 3)
  await checkLayout('replay')
  await visit('Challenger')
  const challenger = await runStudy('challenger', 'Compare challenger methods')
  const study = page.getByRole('link', { name: 'Analysis JSON' })
  const href = await challenger.getAttribute('href')
  await checkLayout('challenger')
  await page.reload()
  await visit('Experiment History')
  await button('Open result').click()
  await page.getByText(/3 simulated agents/).waitFor()
  await visit('Challenger')
  assert.equal(await study.getAttribute('href'), href)
  for (const [name, kind, action] of [
    ['World Model', 'forecast', 'Run world model benchmark'],
    ['Optimizer', 'optimizer', 'Compute Pareto frontier'],
    ['Analytics', 'analytics', 'Run detection & causal check'],
    ['Model Tournament', 'tournament', 'Run RL tournament']
  ]) {
    await visit(name)
    await runStudy(kind, action)
    if (name === 'Analytics') await page.getByText(/· high volume/).first().waitFor()
    await checkLayout(name + ' results')
  }
  await visit('Analytics')
  // Wait for saved Analytics results above IndependentValidation so layout settles before clicking.
  await page.getByText(/· high volume/).first().waitFor()
  await runStudy('reliability', 'Train and freeze detectors')
  await page.getByText(/Development selection:/).waitFor()
  await runStudy('validation', 'Evaluate independent datasets')
  await page.getByText(/Previous completed validation jobs/).waitFor()
  await page.getByLabel('Inspect dataset').selectOption('2')
  await page.getByRole('heading', { name: 'Confusion matrix' }).waitFor()
  await checkLayout('Independent detector validation')
  await visit('Simulation')
  await page.getByLabel('Replay policy').selectOption('custom')
  await study.waitFor()
  await page.getByRole('combobox', { name: 'Checkpoint', exact: true }).selectOption('mappo')
  await button('Run 2D shift simulation').click()
  await page.getByText(/Conservation check/).waitFor()
  await visit('Reports')
  assert.equal(await page.locator('.export-grid a').count(), 8)
  const exports = page.locator('.export-grid a, .export-grid button')
  assert.equal(await exports.count(), 9)
  for (const control of await exports.all()) {
    const label = (await control.textContent())?.trim() || 'export'
    await control.scrollIntoViewIfNeeded()
    const [download] = await Promise.all([
      page.waitForEvent('download', { timeout: 30000 }).catch((err) => {
        throw new Error('Download timed out for "' + label + '": ' + err.message)
      }),
      control.click()
    ])
    assert.equal(await download.failure(), null)
    const data = await readFile(await download.path())
    const extension = download.suggestedFilename().split('.').pop()
    assert.ok(data.length > 500, download.suggestedFilename())
    if (extension === 'json') {
      const report = JSON.parse(data.toString())
      assert.equal(Object.keys(report.studies).length, 7)
      assert.ok(report.studies.validation.result.evaluations.some(row => row.dataset.source === 'bpi2014'))
      assert.equal(report.settings.overdue, -2)
      assert.equal(report.manifest.configuration.environment.num_agents, 3)
      assert.equal(report.manifest.configuration.environment.arrival_counts.length, 42)
    } else if (extension === 'csv') {
      assert.equal(data.toString().trim().split('\n').length, 37)
    } else if (extension === 'html') {
      assert.match(data.toString(), /Additional analyses/)
    } else {
      assert.ok(['pdf', 'docx', 'xlsx'].includes(extension))
      assert.ok(data.toString('ascii', 0, 5).startsWith(extension === 'pdf' ? '%PDF-' : 'PK'))
    }
  }
  assert.deepEqual(errors, [])
  console.log(
    'Passed 14 pages at four widths, control contrast, CSV, negative bonus, saved experiment, replay, seven studies, frozen validation, checkpoint replay, study persistence and nine report downloads.'
  )
} catch (error) {
  // Surface the failure as a CI annotation so it is readable without opening raw logs.
  if (process.env.GITHUB_ACTIONS) {
    const text = String(error?.stack || error).slice(0, 4000) + (errors.length ? '\nCollected: ' + JSON.stringify(errors) : '')
    console.log('::error title=Browser suite (' + engine.name() + ')::' + text.replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A'))
  }
  throw error
} finally {
  await browser.close()
}
