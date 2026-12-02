import DOMPurify from 'dompurify'
import { marked } from 'marked'

/** An agent's markdown as safe HTML: no images (a remote image is a beacon), forms or styles,
 * and links only to https. */
export function renderMarkdown(md: string): string {
  const html = DOMPurify.sanitize(marked.parse(md, { async: false }), {
    FORBID_TAGS: ['img', 'form', 'style', 'input', 'button', 'iframe'],
  })
  const doc = new DOMParser().parseFromString(html, 'text/html')
  for (const a of doc.querySelectorAll('a')) {
    if (!(a.getAttribute('href') ?? '').startsWith('https://')) a.removeAttribute('href')
    else { a.setAttribute('target', '_blank'); a.setAttribute('rel', 'noopener noreferrer') }
  }
  return doc.body.innerHTML
}

export const safeUrl = (u: string | null | undefined) => (u && u.startsWith('https://') ? u : undefined)
