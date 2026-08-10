import { useEffect } from 'react'

const DEFAULT_TITLE = 'NetaTrack — Parliament records, attendance and declared assets'
const DEFAULT_DESCRIPTION =
  "Attendance, questions asked, declared assets and affidavit records for India's MPs, " +
  'drawn from official government sources with a link against every figure.'

function setTag(selector, attr, value) {
  let el = document.head.querySelector(selector)
  if (!el) {
    el = document.createElement('meta')
    const [, key, name] = selector.match(/\[(\w+)="([^"]+)"\]/) || []
    if (key && name) el.setAttribute(key, name)
    document.head.appendChild(el)
  }
  el.setAttribute(attr, value)
}

function setCanonical(url) {
  let link = document.head.querySelector('link[rel="canonical"]')
  if (!link) {
    link = document.createElement('link')
    link.setAttribute('rel', 'canonical')
    document.head.appendChild(link)
  }
  link.setAttribute('href', url)
}

/**
 * Per-route title, description and Open Graph tags.
 *
 * This is client-side, so it works for Google (which executes JS) and for
 * anything else that renders the page, but not for crawlers that only read the
 * raw HTML. Prerendering the 544 profile routes would fix that properly and is
 * the right next step if search traffic matters.
 */
export function useDocumentMeta({ title, description, noIndex } = {}) {
  useEffect(() => {
    const fullTitle = title ? `${title} | NetaTrack` : DEFAULT_TITLE
    const desc = description || DEFAULT_DESCRIPTION

    document.title = fullTitle
    setTag('meta[name="description"]', 'content', desc)
    setTag('meta[property="og:title"]', 'content', fullTitle)
    setTag('meta[property="og:description"]', 'content', desc)
    setTag('meta[property="og:url"]', 'content', window.location.href)
    setTag('meta[name="twitter:card"]', 'content', 'summary')
    setTag('meta[name="twitter:title"]', 'content', fullTitle)
    setTag('meta[name="twitter:description"]', 'content', desc)
    // Search pages and anything user-specific should not be indexed.
    setTag('meta[name="robots"]', 'content', noIndex ? 'noindex,follow' : 'index,follow')
    setCanonical(window.location.href.split('?')[0])

    return () => {
      document.title = DEFAULT_TITLE
    }
  }, [title, description, noIndex])
}

/** JSON-LD for a representative, so search engines can read the record. */
export function usePersonSchema(neta) {
  useEffect(() => {
    const id = 'netatrack-person-schema'
    document.getElementById(id)?.remove()
    if (!neta) return

    const script = document.createElement('script')
    script.id = id
    script.type = 'application/ld+json'
    script.textContent = JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'Person',
      name: neta.name,
      jobTitle: neta.house === 'Lok Sabha' ? 'Member of Parliament, Lok Sabha' : neta.house,
      affiliation: neta.party ? { '@type': 'Organization', name: neta.party } : undefined,
      address: {
        '@type': 'PostalAddress',
        addressRegion: neta.state,
        addressCountry: 'IN',
      },
      url: window.location.href,
      sameAs: [neta.source_prs_url, neta.source_eci_url, neta.source_myneta_url].filter(Boolean),
    })
    document.head.appendChild(script)

    return () => document.getElementById(id)?.remove()
  }, [neta])
}
