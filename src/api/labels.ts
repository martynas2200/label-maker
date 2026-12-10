import { getApi } from './api'
import type { LabelType, LabelRenderResult } from '../types'

const MODULE = 'label_maker.api.labels'

/**
 * Service exposing the Python label rendering API.
 */
export function getLabelService() {
  const api = getApi()

  return {
    /**
     * Returns all Label Type documents configured in Frappe.
     */
    getLabelTypes: (): Promise<LabelType[]> =>
      api.call(`${MODULE}.get_label_types`),

    /**
     * Renders a single label server-side using the Jinja2 template defined
     * in the given Label Type.
     *
     * @param itemData     - Item dict (same shape as returned by the items API)
     * @param labelTypeName - Label Type name (docname)
     * @param extraContext  - Optional extra variables merged into Jinja context
     *                        (e.g. weight, expiry_date, options)
     */
    renderLabel: (
      itemData: Record<string, any>,
      labelTypeName: string,
      extraContext?: Record<string, any>,
    ): Promise<LabelRenderResult> =>
      api.call(`${MODULE}.render_label`, {
        item_data: itemData,
        label_type_name: labelTypeName,
        extra_context: extraContext ?? null,
      }),

    /**
     * Renders multiple labels in a single round-trip.
     *
     * @param itemsData     - Array of item dicts
     * @param labelTypeName - Label Type name
     * @param extraContexts - Optional per-item extra context array
     */
    renderLabelsBatch: (
      itemsData: Record<string, any>[],
      labelTypeName: string,
      extraContexts?: Record<string, any>[],
    ): Promise<LabelRenderResult[]> =>
      api.call(`${MODULE}.render_labels_batch`, {
        items_data: itemsData,
        label_type_name: labelTypeName,
        extra_contexts: extraContexts ?? null,
      }),
  }
}

export type LabelService = ReturnType<typeof getLabelService>
