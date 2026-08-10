/**
 * Build a sitemap covering every profile.
 *
 *   node scripts/generate-sitemap.mjs
 *
 * Reads directly from Supabase with the ANON key — the netas table is
 * world-readable by design, so no server secret is needed here.
 *
 * Runs as part of `npm run build`. If it cannot reach Supabase it writes a
 * sitemap of the static pages and warns, rather than failing the build: a
 * deploy should not be blocked by a sitemap.
 */

import { writeFileSync, mkdirSync, readFileSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../public/sitemap.xml')

/**
 * Vite injects VITE_* variables into the app bundle, not into the environment
 * of a plain node script, so read .env here. Real environment variables win,
 * which is what CI and Vercel supply.
 */
function loadEnvFile(name) {
  const path = resolve(HERE, '..', name)
  if (!existsSync(path)) return
  for (const line of readFileSync(path, 'utf-8').split('\n')) {
    const match = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/)
    if (!match) continue
    const [, key, rawValue] = match
    if (process.env[key]) continue
    process.env[key] = rawValue.replace(/^["']|["']$/g, '').trim()
  }
}

loadEnvFile('.env.local')
loadEnvFile('.env')

const SITE = process.env.VITE_SITE_URL || 'https://netatrack.in'
const SUPABASE_URL = process.env.VITE_SUPABASE_URL
const ANON_KEY = process.env.VITE_SUPABASE_ANON_KEY

const STATIC_PAGES = [
  ['/', '1.0', 'daily'],
  ['/about', '0.5', 'monthly'],
  ['/disclaimer', '0.4', 'yearly'],
  ['/privacy-policy', '0.4', 'yearly'],
  ['/terms-of-use', '0.4', 'yearly'],
  ['/grievance', '0.4', 'yearly'],
]

function urlEntry(path, { priority = '0.6', changefreq = 'weekly', lastmod } = {}) {
  return [
    '  <url>',
    `    <loc>${SITE}${path}</loc>`,
    lastmod ? `    <lastmod>${lastmod}</lastmod>` : null,
    `    <changefreq>${changefreq}</changefreq>`,
    `    <priority>${priority}</priority>`,
    '  </url>',
  ]
    .filter(Boolean)
    .join('\n')
}

async function fetchNetas() {
  if (!SUPABASE_URL || !ANON_KEY) return null

  const rows = []
  const pageSize = 1000
  for (let offset = 0; ; offset += pageSize) {
    const url =
      `${SUPABASE_URL}/rest/v1/netas` +
      `?select=id,updated_at&is_active=eq.true&order=name` +
      `&limit=${pageSize}&offset=${offset}`
    const response = await fetch(url, {
      headers: { apikey: ANON_KEY, Authorization: `Bearer ${ANON_KEY}` },
    })
    if (!response.ok) throw new Error(`Supabase ${response.status}`)
    const batch = await response.json()
    rows.push(...batch)
    if (batch.length < pageSize) break
  }
  return rows
}

let netas = []
try {
  netas = (await fetchNetas()) || []
  if (!netas.length) console.warn('[sitemap] no profiles found — writing static pages only')
} catch (error) {
  console.warn(`[sitemap] could not reach Supabase (${error.message}) — static pages only`)
}

const body = [
  ...STATIC_PAGES.map(([path, priority, changefreq]) =>
    urlEntry(path, { priority, changefreq }),
  ),
  ...netas.map((neta) =>
    urlEntry(`/neta/${neta.id}`, {
      priority: '0.8',
      changefreq: 'weekly',
      lastmod: neta.updated_at ? String(neta.updated_at).slice(0, 10) : undefined,
    }),
  ),
].join('\n')

mkdirSync(dirname(OUT), { recursive: true })
writeFileSync(
  OUT,
  `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${body}\n</urlset>\n`,
  'utf-8',
)

console.log(`[sitemap] ${STATIC_PAGES.length + netas.length} URLs → public/sitemap.xml`)
