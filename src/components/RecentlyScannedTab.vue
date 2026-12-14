<template>
	<div>
		<div class="flex items-center justify-between mb-4">
			<div class="flex items-center gap-2">
				<h2 class="text-lg font-semibold text-gray-900">
					{{ $t("recently_scanned_items") }}
				</h2>
				<span class="text-sm text-gray-500">({{ items.length }})</span>
			</div>
			<Button
				v-if="items.length > 0"
				size="sm"
				@click="$emit('clear')"
				variant="solid"
				theme="red"
				icon-left="lucide-trash-2"
			>
				{{ $t("clear_all") }}
			</Button>
		</div>

		<div v-if="items.length === 0" class="text-center py-12">
			<span class="lucide-inbox size-5 mb-2" aria-hidden="true" />
			<p class="text-gray-500">{{ $t("no_recently_scanned_items") }}</p>
		</div>

		<div v-else class="overflow-x-auto">
			<table class="w-full text-sm">
				<thead class="border-b border-gray-200 bg-gray-50">
					<tr>
						<th class="px-4 py-3 text-left font-semibold text-gray-700">
							{{ $t("item_code") }}
						</th>
						<th class="px-4 py-3 text-left font-semibold text-gray-700">
							{{ $t("item_name") }}
						</th>
						<th class="px-4 py-3 text-left font-semibold text-gray-700">
							{{ $t("uom") }}
						</th>
						<th class="px-4 py-3 text-right font-semibold text-gray-700">
							{{ $t("rate") }}
						</th>
						<th
							v-if="showStockQty"
							class="px-4 py-3 text-right font-semibold text-gray-700"
						>
							{{ $t("stock_qty") }}
						</th>
						<th class="px-4 py-3 text-center font-semibold text-gray-700">
							{{ $t("actions") }}
						</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200">
					<tr
						v-for="item in items"
						:key="item.item_code"
						class="hover:bg-gray-50 transition"
					>
						<td class="px-4 py-3">
							<code
								class="bg-blue-100 px-2 py-1 rounded text-xs font-mono text-blue-900"
								>{{ item.item_code }}</code
							>
						</td>
						<td class="px-4 py-3 font-medium text-gray-900">{{ item.item_name }}</td>
						<td class="px-4 py-3 text-gray-600">
							{{ item.uom || item.stock_uom }}
						</td>
						<td class="px-4 py-3 text-right font-semibold text-gray-900">
							€{{ (item.standard_rate || 0).toFixed(2) }}
						</td>
						<td v-if="showStockQty" class="px-4 py-3 text-right text-gray-600">
							{{ item.stock_qty || 0 }}
						</td>
						<td class="px-4 py-3 text-center">
							<div class="flex items-center justify-center gap-2">
								<Button
									size="sm"
									@click="$emit('add', item)"
									variant="solid"
									theme="green"
									icon="lucide-plus"
									:label="$t('add')"
								/>
								<Button
									size="sm"
									@click="$emit('open-weigh', item)"
									variant="ghost"
									theme="blue"
									icon="lucide-scale"
									:label="$t('weight_label')"
								/>
							</div>
						</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script>
import { Button } from "frappe-ui";

export default {
	name: "RecentlyScannedTab",
	components: { Button },
	props: {
		items: Array,
		showStockQty: Boolean,
	},
	emits: ["clear", "add", "open-weigh"],
};
</script>
