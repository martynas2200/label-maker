<template>
	<div class="sticky top-0 bg-white border-b border-gray-200 shadow-sm z-10">
		<div class="max-w-7xl py-4 px-6 mx-auto">
			<div class="flex items-center justify-between">
				<div class="flex items-center gap-5">
					<img
						v-if="brandLogo"
						:src="brandLogo"
						alt=""
						aria-hidden="true"
						class="h-8 w-auto max-w-32 object-contain"
					/>
					<div>
						<h1
							:class="
								brandLogo
									? 'text-xl font-semibold text-gray-700'
									: 'text-2xl font-bold text-gray-900'
							"
						>
							{{ stockTakingMode ? $t("stock_taking") : $t("labels") }}
						</h1>
						<div
							v-if="wsConnected"
							class="flex items-center gap-2 text-sm text-green-600"
							@mouseover="showConnectedText = true"
							@mouseleave="showConnectedText = false"
						>
							<span
								class="inline-block w-2 h-2 bg-green-500 rounded-full animate-pulse"
							></span>
							<span v-show="showConnectedText">{{ $t("scanner_connected") }}</span>
						</div>
						<div
							v-else-if="showReconnectButton"
							class="flex items-center gap-2 text-sm text-red-600"
						>
							<span class="inline-block w-2 h-2 bg-red-500 rounded-full"></span>
							<span>{{ $t("scanner_disconnected") }}</span>
						</div>
					</div>
				</div>
				<div class="flex items-center gap-4">
					<Button
						v-if="showReconnectButton"
						size="sm"
						@click="$emit('reconnect')"
						variant="solid"
						icon-left="lucide-plug"
					>
						{{ $t("reconnect") }}
					</Button>
					<Dropdown
						:options="[
							{
								group: $t('options'),
								items: [
									{
										label: $t('show_stock_qty'),
										switch: true,
										switchValue: showStockQty,
										onClick: (val) => $emit('update:showStockQty', val),
									},
									wsConnected
										? {
												label: $t('show_input'),
												switch: true,
												switchValue: showInputManually,
												onClick: (val) =>
													$emit('update:showInputManually', val),
										  }
										: null,
									{
										label: $t('speak_price'),
										switch: true,
										switchValue: speakPrice,
										onClick: (val) => $emit('update:speakPrice', val),
									},
									{
										label: $t('speak_quantity'),
										switch: true,
										switchValue: speakQuantity,
										onClick: (val) => $emit('update:speakQuantity', val),
									},
									{
										label: $t('cards_view'),
										switch: true,
										switchValue: cardsView,
										onClick: (val) => $emit('update:cardsView', val),
									},
									{
										label: !stockTakingMode ? $t('stock_take') : $t('labels'),
										icon: 'repeat',
										onClick: () =>
											$emit('update:stockTakingMode', !stockTakingMode),
									},
								],
							},
							{
								group: $t('navigation'),
								items: [
									...(apps.data || []).map((app) => ({
										label: app.title,
										icon: app.logo,
										component: h(
											'a',
											{
												class: 'flex items-center gap-2 p-1.5 rounded hover:bg-surface-gray-2',
												href: app.route,
											},
											[
												h('img', { src: app.logo, class: 'size-6' }),
												h(
													'span',
													{
														class: 'max-w-18 text-base text-ink-gray-7 w-full truncate',
													},
													app.title
												),
											]
										),
									})),
									{
										label: $t('log_out'),
										icon: 'log-out',
										onClick: this.logOut,
									},
								],
							},
						]"
					>
						<Button size="sm" variant="outline" theme="gray">
							<FeatherIcon name="more-horizontal" class="w-4 h-4" />
						</Button>
					</Dropdown>
					<Button
						v-if="!stockTakingMode && currentListLength > 0 && cardsView"
						size="sm"
						@click="$emit('clear')"
						icon-left="lucide-trash-2"
						variant="subtle"
						theme="red"
					>
						{{ $t("clear") }}
					</Button>
					<Button
						v-if="!stockTakingMode"
						:loading="printing"
						@click="$emit('print')"
						:disabled="currentListLength === 0"
						icon-left="lucide-printer"
						variant="solid"
						theme="blue"
					>
						{{ $t("print") }} ({{ currentListLength }})
					</Button>
				</div>
			</div>
		</div>
	</div>
</template>

<script>
import { h } from "vue";
import { Button, Dropdown, FeatherIcon } from "frappe-ui";
import { apps } from "../resources/all";
import { getApi } from "../api/api";

export default {
	name: "AppHeader",
	components: { Button, Dropdown, FeatherIcon },
	props: {
		wsConnected: Boolean,
		showReconnectButton: Boolean,
		showStockQty: Boolean,
		showInputManually: Boolean,
		speakPrice: Boolean,
		speakQuantity: Boolean,
		cardsView: Boolean,
		stockTakingMode: Boolean,
		currentListLength: Number,
		printing: Boolean,
	},
	emits: [
		"update:showStockQty",
		"update:showInputManually",
		"update:speakPrice",
		"update:speakQuantity",
		"update:cardsView",
		"update:stockTakingMode",
		"print",
		"clear",
		"reconnect",
	],
	data() {
		return {
			showConnectedText: true,
		};
	},
	mounted() {
		setTimeout(() => {
			this.showConnectedText = false;
		}, 15000);
	},
	setup() {
		apps.fetch();
		return {
			apps,
			h,
			brandLogo: window.brand_logo || null,
		};
	},
	methods: {
		logOut() {
			getApi()
				.call("logout")
				.then(() => {
					window.location.reload();
				})
				.catch((err) => {
					console.error("Logout failed:", err);
				});
		},
	},
};
</script>
