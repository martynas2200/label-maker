<template>
	<div class="app-header sticky top-0 bg-white border-b border-gray-200 shadow-sm z-10">
		<div class="max-w-7xl py-3 px-4 mx-auto sm:py-4 sm:px-6">
			<div
				class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between sm:gap-4"
			>
				<div class="flex min-w-0 items-center gap-3 sm:gap-5">
					<img
						v-if="brandLogo"
						:src="brandLogo"
						alt=""
						aria-hidden="true"
						class="h-7 w-auto max-w-24 object-contain sm:h-8 sm:max-w-32"
					/>
					<div class="min-w-0">
						<h1
							:class="
								brandLogo
									? 'text-base font-semibold text-gray-700 sm:text-xl'
									: 'text-lg font-bold text-gray-900 sm:text-2xl'
							"
							class="truncate"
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
				<div class="flex min-w-0 items-center gap-2 sm:gap-4">
					<Button
						v-if="showReconnectButton"
						size="sm"
						@click="$emit('reconnect')"
						variant="solid"
						icon-left="lucide-plug"
						:title="$t('reconnect')"
					>
						<span class="hidden sm:inline">{{ $t("reconnect") }}</span>
					</Button>
					<Select
						v-if="!stockTakingMode && labelTypeOptions.length > 1"
						:model-value="labelType"
						:options="labelTypeOptions"
						:placeholder="$t('label_type')"
						size="sm"
						variant="outline"
						class="min-w-0 grow sm:min-w-40 sm:grow-0"
						@update:model-value="(value) => $emit('update:labelType', value)"
					/>
					<LabelOptionsPopover
						v-if="!stockTakingMode"
						:model-value="labelOptionValues"
						:options="labelOptions"
						@update:model-value="(value) => $emit('update:labelOptionValues', value)"
					/>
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
						:title="$t('clear')"
					>
						<span class="hidden sm:inline">{{ $t("clear") }}</span>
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
						<span class="hidden sm:inline">{{ $t("print") }} </span>({{
							currentListLength
						}})
					</Button>
				</div>
			</div>
		</div>
		<div
			v-if="announcementWidget && (!dismissibleAnnouncementWidget || !announcementDismissed)"
			class="border-b max-w-7xl py-1 px-4 mx-auto sm:px-6"
			:style="announcementStyle"
		>
			<div class="max-w-7xl mx-auto flex items-center gap-3">
				<div
					class="prose prose-sm max-w-none max-h-[10em] flex-1 overflow-y-auto"
					v-html="announcementWidget"
				></div>
				<Button
					v-if="dismissibleAnnouncementWidget"
					class="shrink-0"
					variant="subtle"
					theme="gray"
					aria-label="Dismiss announcement"
					@click="dismissAnnouncement"
				>
					<FeatherIcon name="x" class="w-4 h-4" />
				</Button>
			</div>
		</div>
	</div>
</template>

<script>
import { h } from "vue";
import { Button, Dropdown, FeatherIcon, Select } from "frappe-ui";
import { apps } from "../resources/all";
import { getApi } from "../api/api";
import LabelOptionsPopover from "./LabelOptionsPopover.vue";

const DISMISSED_ANNOUNCEMENT_KEY = "dismissed_announcement_widget";
const DISMISSED_ANNOUNCEMENT_AT_KEY = "dismissed_announcement_widget_at";
const DISMISSAL_TTL = 24 * 60 * 60 * 1000;

function isAnnouncementDismissed() {
	if (localStorage.getItem(DISMISSED_ANNOUNCEMENT_KEY) !== true) return false;

	const dismissedAt = Number(localStorage.getItem(DISMISSED_ANNOUNCEMENT_AT_KEY));
	if (!dismissedAt || Date.now() - dismissedAt >= DISMISSAL_TTL) {
		localStorage.removeItem(DISMISSED_ANNOUNCEMENT_KEY);
		localStorage.removeItem(DISMISSED_ANNOUNCEMENT_AT_KEY);
		return false;
	}

	return true;
}
function hasAnnouncementContent(html) {
	if (!html) return false;
	return html.replace(/<[^>]*>/g, "").trim() !== "" || html.includes("<img");
}

export default {
	name: "AppHeader",
	components: { Button, Dropdown, FeatherIcon, Select, LabelOptionsPopover },
	props: {
		wsConnected: Boolean,
		showReconnectButton: Boolean,
		showStockQty: Boolean,
		showInputManually: Boolean,
		speakPrice: Boolean,
		speakQuantity: Boolean,
		cardsView: Boolean,
		stockTakingMode: Boolean,
		labelType: String,
		labelTypes: { type: Array, default: () => [] },
		labelOptions: { type: Array, default: () => [] },
		labelOptionValues: { type: Object, default: () => ({}) },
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
		"update:labelType",
		"update:labelOptionValues",
		"print",
		"clear",
		"reconnect",
	],
	data() {
		return {
			showConnectedText: true,
			announcementDismissed: isAnnouncementDismissed(),
		};
	},
	computed: {
		labelTypeOptions() {
			return (this.labelTypes || []).map((lt) => ({
				label: lt.label_name || lt.name,
				value: lt.name,
			}));
		},
		announcementStyle() {
			const color = this.announcementWidgetColor || "#2490ef";
			return {
				"--announcement-color": color,
				borderColor: color,
				backgroundColor: `color-mix(in srgb, ${color} 10%, white)`,
				color,
			};
		},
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
			announcementWidget: hasAnnouncementContent(window.announcement_widget)
				? window.announcement_widget
				: null,
			announcementWidgetColor: window.announcement_widget_color || null,
			dismissibleAnnouncementWidget: window.dismissible_announcement_widget === true,
		};
	},
	methods: {
		dismissAnnouncement() {
			localStorage.setItem(DISMISSED_ANNOUNCEMENT_KEY, true);
			localStorage.setItem(DISMISSED_ANNOUNCEMENT_AT_KEY, String(Date.now()));
			this.announcementDismissed = true;
		},
		logOut() {
			localStorage.removeItem(DISMISSED_ANNOUNCEMENT_KEY);
			localStorage.removeItem(DISMISSED_ANNOUNCEMENT_AT_KEY);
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
