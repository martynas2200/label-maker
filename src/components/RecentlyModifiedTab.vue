<template>
	<div>
		<div class="flex items-center justify-between mb-4">
			<div class="flex items-center gap-2">
				<h2 class="text-lg font-semibold text-gray-900">
					{{ $t("recently_modified_item_prices") }}
				</h2>
				<span class="text-sm text-gray-500">({{ items.length }})</span>
			</div>
			<Button
				size="sm"
				:loading="loading"
				@click="$emit('refresh')"
				variant="subtle"
				icon-left="lucide-refresh-cw"
			>
				{{ $t("refresh") }}
			</Button>
		</div>

		<div v-if="items.length === 0" class="text-center py-12">
			<span class="lucide-inbox size-5 mb-2" aria-hidden="true" />
			<p class="text-gray-500">
				{{ $t("no_recently_modified_item_prices") }}
			</p>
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
						:key="`${item.item_code}-${item.uom || item.stock_uom}`"
						:class="{
							'recently-modified-row--live': animatedItemCodes.includes(
								item.item_code
							),
						}"
						class="hover:bg-gray-50 transition"
					>
						<td class="px-4 py-3" @click="$emit('open-details', item)">
							<code
								class="bg-gray-100 px-2 py-1 rounded text-xs font-mono text-gray-900"
								>{{ item.item_code }}</code
							>
						</td>
						<td
							:class="[
								'cursor-pointer px-4 py-3 font-medium',
								item.disabled ? 'text-red-700 line-through' : 'text-gray-900',
							]"
							@click="$emit('open-details', item)"
						>
							{{ item.item_name }}
						</td>
						<td class="px-4 py-3 text-right font-semibold text-gray-900">
							€{{ (item.standard_rate || 0).toFixed(2) }} /
							{{ item.uom || item.stock_uom }}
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
									variant="outline"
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
	name: "RecentlyModifiedTab",
	components: { Button },
	props: {
		items: Array,
		showStockQty: Boolean,
		loading: Boolean,
		animatedItemCodes: {
			type: Array,
			default: () => [],
		},
	},
	emits: ["refresh", "add", "open-weigh", "open-details"],
};
</script>
