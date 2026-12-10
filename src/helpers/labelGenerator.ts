

import { type Item, type LabelType, type HtmlRenderResult, type ZplRenderResult, type LabelRenderResult } from '../types'
import { getLabelService } from '../api/labels'
import { printZpl } from './zebraPrint'

export interface PrintOutcome {
  format: 'html' | 'zpl'
  labelCount: number
  printerName?: string
}

export interface WeightedLabelContext {
  weight?: number
  total_price?: number
  expiry_date?: string | null
  /** Named label options from Label Maker Settings, e.g. {"Add package fee": true} */
  options?: Record<string, boolean>
}

export class TemplatedLabelPrinter {
  private readonly labelType: LabelType
  private readonly items: Item[]
  private readonly extraContexts: WeightedLabelContext[]

  onZpl: ((zplStrings: string[]) => void | Promise<void>) | null = null

  constructor(
    labelType: LabelType,
    items: Item[],
    extraContexts: WeightedLabelContext[] = [],
  ) {
    this.labelType = labelType
    this.items = items
    this.extraContexts = extraContexts
  }

  async print(): Promise<PrintOutcome> {
    if (this.items.length === 0) {
      throw new Error('No data to print')
    }

    const service = getLabelService()
    // Render errors are re-thrown so callers can show a single localized toast.
    const results: LabelRenderResult[] = await service.renderLabelsBatch(
      this.items as unknown as Record<string, any>[],
      this.labelType.name,
      this.extraContexts.length > 0 ? (this.extraContexts as Record<string, any>[]) : undefined,
    )

    if (this.labelType.print_format === 'zpl') {
      const zplStrings = (results as ZplRenderResult[])
        .map((r) => r.zpl)
        .filter(Boolean)

      if (this.onZpl) {
        await this.onZpl(zplStrings)
        return { format: 'zpl', labelCount: zplStrings.length }
      }

      const printer = await printZpl(zplStrings, {
        name: this.labelType.printer_name,
        uid: this.labelType.printer_uid,
      })
      return {
        format: 'zpl',
        labelCount: zplStrings.length,
        printerName: printer.name,
      }
    }

    const htmlResults = results as HtmlRenderResult[]
    await this._printHtml(htmlResults)
    return { format: 'html', labelCount: htmlResults.length }
  }

  private isItInAppMode(): boolean {
    return (
      window.matchMedia('(display-mode: standalone)').matches ||
      window.matchMedia('(display-mode: fullscreen)').matches
    )
  }

  private async _printHtml(results: HtmlRenderResult[]): Promise<void> {
    const popup = window.open(
      '',
      '_blank',
      this.isItInAppMode() ? 'width=250,height=300' : 'width=800,height=600',
    )
    if (popup == null) {
      alert('Please allow popups for this site')
      return
    }

    const csp = popup.document.createElement('meta')
    csp.httpEquiv = 'Content-Security-Policy'
    csp.content =
      "script-src 'none'; object-src 'none'; frame-src 'none'; base-uri 'none'; img-src 'self' data:; style-src 'unsafe-inline'"
    popup.document.head.appendChild(csp)

    popup.document.title = `${results.length} labels to be printed`

    // Inject CSS from first. At the moment we don't support multiple label types in one print job.
    if (results.length > 0) {
      const style = popup.document.createElement('style')
      style.textContent = this._pageCSS() + '\n' + results[0].css
      popup.document.head.appendChild(style)
    }

    for (const result of results) {
      const div = popup.document.createElement('div')
      div.className = 'label'
      div.innerHTML = result.html
      popup.document.body.appendChild(div)
    }

    popup.addEventListener('afterprint', () => popup.close())
    popup.print()
  }

  private _pageCSS(): string {
    const colCount = Math.max(1, this.labelType.columns ?? 1)
    const w = this.labelType.width ?? 50
    return [
      '@media print {',
      '  body { margin: 0; padding: 0; }',
      '}',
      'body {',
      `  display: flex; flex-wrap: wrap; max-width: ${colCount * w}mm;`,
      '}',
      '.label { all: revert; position: relative; background: white; color: black; box-sizing: border-box; overflow: hidden; }',
    ].join('\n')
  }
}
