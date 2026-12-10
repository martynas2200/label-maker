<template>
	<div class="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
		<!-- Header -->
		<AppHeader
			:ws-connected="wsConnected"
			:show-reconnect-button="showReconnectButton"
			v-model:show-stock-qty="showStockQty"
			v-model:show-input-manually="showInputManually"
			v-model:speak-price="speakPrice"
			v-model:speak-quantity="speakQuantity"
			v-model:cards-view="cardsView"
			v-model:stock-taking-mode="stockTakingMode"
			v-model:label-type="selectedLabelType"
			:label-types="labelTypes"
			:label-options="selectedLabelOptions"
			:label-option-values="labelOptionValues"
			:current-list-length="currentList.length"
			:printing="printing"
			@print="onPrint"
			@update:label-option-values="onLabelOptionValues"
			@clear="clearCurrentList"
			@reconnect="handleReconnect"
		/>

		<!-- Main Content -->
		<div class="max-w-7xl py-4 px-3 mx-auto sm:py-6 sm:px-6">
			<!-- Stock Taking View -->
			<StockTakingView
				v-if="stockTakingMode"
				:initial-barcode="pendingInventoryBarcode"
				@exit="stockTakingMode = false"
				@initial-barcode-processed="pendingInventoryBarcode = ''"
			/>

			<!-- Normal label mode content -->
			<template v-else>
				<!-- Barcode Input Section -->
				<BarcodeInput
					v-if="!wsConnected || showInputManually"
					ref="barcodeInputRef"
					v-model="barcode"
					@scan="processBarcode"
				/>

				<!-- Current List Section (shown when there are items) -->
				<!-- Style: List -->
				<CurrentListTable
					v-if="currentList.length > 0 && !cardsView"
					:items="currentList"
					:show-stock-qty="showStockQty"
					@clear="clearCurrentList"
					@remove="removeFromCurrent"
					@open-weigh="openWeigh"
					@open-details="openItemDetails"
				/>

				<!-- Second style: Cards -->
				<CurrentListCards
					v-if="currentList.length > 0 && cardsView"
					:items="currentList"
					:show-stock-qty="showStockQty"
					:show-dim-effect="showDimEffect"
					@remove="removeFromCurrent"
					@open-weigh="openWeigh"
					@open-details="openItemDetails"
				/>

				<!-- Tabs Section (hidden when current list has items) -->
				<div v-if="currentList.length === 0">
					<Tabs
						as="div"
						class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden"
						v-model="state.index"
						:tabs="tabs"
					>
						<template #tab-panel="{ tab }">
							<div class="p-6">
								<!-- Recently Modified Tab -->
								<RecentlyModifiedTab
									v-if="tab.key === 'modified'"
									:items="recentlyModified"
									:show-stock-qty="showStockQty"
									:animated-item-codes="animatedItemCodes"
									:loading="loadingModified"
									@refresh="loadRecentlyModified(true)"
									@add="addToCurrent"
									@open-weigh="openWeigh"
								/>

								<!-- Recently Scanned Tab -->
								<RecentlyScannedTab
									v-else
									:items="recentlyScanned"
									:show-stock-qty="showStockQty"
									@clear="clearRecentlyScanned"
									@add="addToCurrent"
									@open-weigh="openWeigh"
								/>
							</div>
						</template>
					</Tabs>
				</div>
			</template>
		</div>

		<ScanLoadingOverlay :visible="isProcessing" />

		<!-- Weight Modal -->
		<WeightLabelModal
			v-if="weightModalItem"
			v-model="weightModalOpen"
			:item="weightModalItem"
		/>

		<!-- Item Details Modal -->
		<ItemDetailsModal
			v-if="itemDetailsModalItem"
			v-model="itemDetailsModalOpen"
			:item="itemDetailsModalItem"
		/>

		<!-- Toast notifications are handled by frappe-ui ?? -->
	</div>
</template>

<script>
import { Button, Tabs } from "frappe-ui";
import { onMounted, onUnmounted, ref, computed, watch, reactive } from "vue";
import { useBarcodeScanner } from "./composables/useBarcodeScanner";
import { getItemService } from "./api/items";
import { getWebSocketService } from "./api/websocket";
import { getLabelService } from "./api/labels";
import { getSettingsService } from "./api/settings";
import { connectFrappeRealtime, onItemPriceChanged } from "./api/frappeRealtime";
import { TemplatedLabelPrinter } from "./helpers/labelGenerator";
import { toast } from "./helpers/toast";
import AppHeader from "./components/AppHeader.vue";
import BarcodeInput from "./components/BarcodeInput.vue";
import CurrentListTable from "./components/CurrentListTable.vue";
import CurrentListCards from "./components/CurrentListCards.vue";
import RecentlyModifiedTab from "./components/RecentlyModifiedTab.vue";
import RecentlyScannedTab from "./components/RecentlyScannedTab.vue";
import WeightLabelModal from "./components/WeightLabelModal.vue";
import ItemDetailsModal from "./components/ItemDetailsModal.vue";
import StockTakingView from "./components/StockTakingView.vue";
import ScanLoadingOverlay from "./components/ScanLoadingOverlay.vue";
import { useI18n } from "vue-i18n";

export default {
	name: "LabelMaker",
	components: {
		Button,
		Tabs,
		AppHeader,
		BarcodeInput,
		CurrentListTable,
		CurrentListCards,
		RecentlyModifiedTab,
		RecentlyScannedTab,
		WeightLabelModal,
		ItemDetailsModal,
		StockTakingView,
		ScanLoadingOverlay,
	},
	setup() {
		const { t } = useI18n();
		const itemService = getItemService();
		const websocket = getWebSocketService();
		const labels = getLabelService();
		const settingsSvc = getSettingsService();

		const tabs = [
			{ label: t("recently_modified"), key: "modified" },
			{ label: t("recently_scanned"), key: "scanned" },
		];

		const readStoredBoolean = (key, defaultValue) => {
			const value = localStorage.getItem(key);
			return value === null ? defaultValue : value === "true";
		};

		const LABEL_OPTION_STORAGE_KEY = "labelOptionValues";

		// Persisted as { [labelTypeName]: { [optionName]: boolean } }
		function readLabelOptionStore() {
			try {
				const raw = localStorage.getItem(LABEL_OPTION_STORAGE_KEY);
				const parsed = raw ? JSON.parse(raw) : {};
				return parsed && typeof parsed === "object" ? parsed : {};
			} catch (e) {
				console.error("Failed to read stored label options:", e);
				return {};
			}
		}

		function writeLabelOptionStore(store) {
			try {
				localStorage.setItem(LABEL_OPTION_STORAGE_KEY, JSON.stringify(store));
			} catch (e) {
				console.error("Failed to persist label options:", e);
			}
		}
		const storedSpeakPrice = readStoredBoolean("speakPrice", true);
		const storedSpeakQuantity = readStoredBoolean("speakQuantity", false);
		const state = reactive({ index: 0 });
		const showStockQty = ref(readStoredBoolean("showStockQty", false));
		const speakPrice = ref(storedSpeakPrice && !storedSpeakQuantity);
		const speakQuantity = ref(storedSpeakQuantity);
		const currentList = ref([]); // Items ready to print
		const recentlyScanned = ref(
			localStorage.getItem("recentlyScanned")
				? JSON.parse(localStorage.getItem("recentlyScanned"))
				: []
		);
		const recentlyModified = ref([]);
		const loadingModified = ref(false);
		const printing = ref(false);
		const cardsView = ref(readStoredBoolean("cardsView", true));
		const showInputManually = ref(readStoredBoolean("showInputManually", false));
		const stockTakingMode = ref(false);
		const pendingInventoryBarcode = ref("");
		const labelTypes = ref([]);
		const selectedLabelType = ref(localStorage.getItem("labelType") || "");
		const labelOptions = ref([]);
		const labelOptionValues = ref({});
		const selectedLabelOptions = computed(() =>
			(labelOptions.value || [])
				.filter((o) => o.label_type === selectedLabelType.value && o.option_name)
				.map((o) => o.option_name)
		);

		/** Load stored values for the current label type, defaulting to off. */
		function syncLabelOptionValues() {
			const saved = readLabelOptionStore()[selectedLabelType.value] || {};
			const next = {};
			for (const name of selectedLabelOptions.value) {
				next[name] = !!saved[name];
			}
			labelOptionValues.value = next;
		}

		function onLabelOptionValues(value) {
			labelOptionValues.value = { ...(value || {}) };
			const store = readLabelOptionStore();
			store[selectedLabelType.value] = labelOptionValues.value;
			writeLabelOptionStore(store);
		}

		const weightModalOpen = ref(false);
		const weightModalItem = ref(null);
		const itemDetailsModalOpen = ref(false);
		const itemDetailsModalItem = ref(null);
		const showDimEffect = ref(false);
		const animatedItemCodes = ref([]);
		let dimTimer = null;
		let stopItemPriceChangedListener = null;

		const { barcode, barcodeInputRef, focusInput, processBarcode, isProcessing } =
			useBarcodeScanner({
				active: computed(() => !stockTakingMode.value),
				getSpeechRequest: () => {
					if (speakQuantity.value)
						return { language: navigator.language, speechType: "quantity" };
					if (speakPrice.value)
						return { language: navigator.language, speechType: "price" };
					return null;
				},
				onInventoryCommand: (inventoryBarcode) => {
					pendingInventoryBarcode.value = inventoryBarcode;
					stockTakingMode.value = true;
				},
				onItem: (item) => {
					// Add to current list (remove duplicates, keep order)
					currentList.value = [
						item,
						...currentList.value.filter((i) => i.item_code !== item.item_code),
					].slice(0, 50);
					const { barcodes: _barcodes, ...historyItem } = item;

					// Also add to history (remove duplicates, keep order)
					recentlyScanned.value = [
						historyItem,
						...recentlyScanned.value.filter(
							(i) => i.item_code !== historyItem.item_code
						),
					].slice(0, 50);
					localStorage.setItem("recentlyScanned", JSON.stringify(recentlyScanned.value));

					// Trigger dim effect for other items
					triggerDimEffect();
					const isPackaged = Boolean(item.is_packaged);

					toast({
						title: t(isPackaged ? "packaged_item_added" : "item_added", {
							code: item.item_code,
						}),
						variant: "success",
						timeout: 2,
					});
				},
			});

		const wsConnected = computed(() => websocket.state.connected);
		const showReconnectButton = computed(() => {
			return (
				!websocket.state.connected &&
				websocket.state.reconnectAttempts >= websocket.state.maxReconnectAttempts &&
				websocket.state.url !== ""
			);
		});
		function triggerDimEffect() {
			if (dimTimer) {
				clearTimeout(dimTimer);
			}

			showDimEffect.value = true;

			dimTimer = setTimeout(() => {
				showDimEffect.value = false;
			}, 10000);
		}

		async function loadRecentlyModified(forced = false) {
			loadingModified.value = true;
			try {
				recentlyModified.value = await itemService.getRecentlyModifiedItems(forced);
				if (recentlyModified.value.length > 0 && forced) {
					toast({
						title: t("loaded_items", { count: recentlyModified.value.length }),
						variant: "success",
						timeout: 2,
					});
				}
			} catch (e) {
				console.error("Load recently modified error:", e);
				if (forced) {
					toast({
						title: t("failed_to_load_items"),
						text: String(e?.message || e),
						variant: "warning",
					});
				}
			} finally {
				loadingModified.value = false;
			}
		}

		async function loadLabelTypes(cfg) {
			try {
				const settings = cfg ?? (await settingsSvc.get().catch(() => ({})));
				const types = await labels.getLabelTypes();
				// Weighted types require the weight modal, so they are not offered here
				labelTypes.value = (Array.isArray(types) ? types : []).filter(
					(lt) => Number(lt.weighted) !== 1
				);
				labelOptions.value = Array.isArray(settings?.label_options)
					? settings.label_options
					: [];

				const names = labelTypes.value.map((lt) => lt.name);
				if (!names.includes(selectedLabelType.value)) {
					const preferred = settings?.default_label_type;
					selectedLabelType.value = names.includes(preferred)
						? preferred
						: names[0] || "";
				}
				syncLabelOptionValues();
			} catch (e) {
				console.error("Failed to load label types:", e);
			}
		}

		watch(selectedLabelType, (value) => {
			if (value) localStorage.setItem("labelType", value);
			syncLabelOptionValues();
		});

		async function onPrint() {
			if (currentList.value.length === 0) {
				toast({
					title: t("nothing_to_print"),
					text: t("please_add_some_items_first"),
					variant: "warning",
				});
				return;
			}

			printing.value = true;
			try {
				let labelType = labelTypes.value.find((lt) => lt.name === selectedLabelType.value);
				if (!labelType) {
					await loadLabelTypes();
					labelType = labelTypes.value.find((lt) => lt.name === selectedLabelType.value);
				}
				if (!labelType) throw new Error(t("label_type_not_found"));

				// Named options apply to every label in the batch
				const options = { ...labelOptionValues.value };
				const extraContexts = selectedLabelOptions.value.length
					? currentList.value.map(() => ({ options }))
					: undefined;

				const printer = new TemplatedLabelPrinter(
					labelType,
					currentList.value,
					extraContexts
				);
				const outcome = await printer.print();
				toast({
					title: `Printing ${currentList.value.length} label${
						currentList.value.length === 1 ? "" : "s"
					}`,
					text: `${t("label_type")}: ${labelType.label_name || labelType.name}${
						outcome.printerName ? ` → ${outcome.printerName}` : ""
					}`,
					variant: "success",
				});

				currentList.value = [];
			} catch (e) {
				console.error("Print error:", e);
				toast({
					title: t("print_failed"),
					text: String(e?.message || e),
					variant: "warning",
				});
			} finally {
				printing.value = false;
			}
		}

		function addToCurrent(item) {
			void (async () => {
				try {
					const itemCode = item?.item_code;
					if (!itemCode) {
						throw new Error(t("item_not_found"));
					}

					if (!Array.isArray(item.barcodes)) {
						item = await itemService.getItem(itemCode);
					}

					if (!item) {
						throw new Error(t("item_not_found"));
					}

					currentList.value = [
						item,
						...currentList.value.filter((i) => i.item_code !== item.item_code),
					].slice(0, 50);

					triggerDimEffect();
					toast({
						title: t("item_added_to_print_list"),
						variant: "success",
						timeout: 2,
					});
				} catch (e) {
					console.error("Add item error:", e);
					toast({
						title: t("failed_to_load_items"),
						text: String(e?.message || e),
						variant: "warning",
					});
				}
			})();
		}

		function removeFromCurrent(itemCode) {
			currentList.value = currentList.value.filter((i) => i.item_code !== itemCode);
		}

		function clearCurrentList() {
			currentList.value = [];
			toast({
				title: t("list_cleared"),
				variant: "success",
				timeout: 5,
			});
		}

		function clearRecentlyScanned() {
			recentlyScanned.value = [];
			localStorage.removeItem("recentlyScanned");
		}

		/**
		 * Open weight modal for an item
		 */
		function openWeigh(item) {
			weightModalItem.value = item;
			weightModalOpen.value = true;
		}

		function openItemDetails(item) {
			itemDetailsModalItem.value = item;
			itemDetailsModalOpen.value = true;
		}

		function handleReconnect() {
			toast({
				title: t("reconnecting_websocket"),
				variant: "info",
				timeout: 2,
			});
			websocket.manualReconnect();
		}

		onMounted(async () => {
			try {
				stopItemPriceChangedListener = onItemPriceChanged((message) => {
					if (!message.item_code) return;

					if (message.method === "after_delete") {
						recentlyModified.value = recentlyModified.value.filter(
							(item) => item.item_code !== message.item_code
						);
						return;
					}

					const updatedItem = {
						item_code: message.item_code,
						item_name: message.item_name || message.item_code,
						standard_rate: message.standard_rate || 0,
						uom: message.uom || message.stock_uom || "",
						stock_uom: message.stock_uom || "",
						stock_qty: message.stock_qty || 0,
						disabled: message.disabled || false,
					};
					recentlyModified.value = [
						updatedItem,
						...recentlyModified.value.filter(
							(item) =>
								item.item_code !== message.item_code ||
								(item.uom || item.stock_uom) !== updatedItem.uom
						),
					].slice(0, 50);
					animatedItemCodes.value = [
						...new Set([...animatedItemCodes.value, message.item_code]),
					];
				});

				const cfg = await settingsSvc.get();

				void loadLabelTypes(cfg);

				// Connect websocket if configured
				if (cfg?.ws_address) {
					websocket.connect(cfg.ws_address);
				} else {
					// If no websocket, focus input for manual entry
					showInputManually.value = true;
				}
				void connectFrappeRealtime();

				// Load recently modified items
				await loadRecentlyModified(false);

				// Focus input if no websocket
				if (!wsConnected.value) {
					focusInput();
				}
			} catch (e) {
				console.error("Initialization error:", e);
				toast({
					title: t("initialization_failed"),
					text: String(e?.message || e),
					variant: "warning",
				});
			}
		});

		watch(showStockQty, (value) => localStorage.setItem("showStockQty", String(value)));
		watch(cardsView, (value) => localStorage.setItem("cardsView", String(value)));
		watch(showInputManually, (value) => {
			localStorage.setItem("showInputManually", String(value));
			if (value) {
				setTimeout(() => focusInput(), 100);
			}
		});
		watch(speakPrice, (value) => {
			if (value) speakQuantity.value = false;
			localStorage.setItem("speakPrice", String(value));
		});
		watch(speakQuantity, (value) => {
			if (value) speakPrice.value = false;
			localStorage.setItem("speakQuantity", String(value));
		});

		// Cleanup on unmount
		onUnmounted(() => {
			stopItemPriceChangedListener?.();
			if (dimTimer) {
				clearTimeout(dimTimer);
			}
		});
		return {
			tabs,
			state,
			showStockQty,
			speakPrice,
			speakQuantity,
			currentList,
			recentlyScanned,
			recentlyModified,
			animatedItemCodes,
			loadingModified,
			barcode,
			barcodeInputRef,
			wsConnected,
			showReconnectButton,
			printing,
			cardsView,
			showInputManually,
			stockTakingMode,
			pendingInventoryBarcode,
			labelTypes,
			selectedLabelType,
			selectedLabelOptions,
			labelOptionValues,
			onLabelOptionValues,
			weightModalOpen,
			weightModalItem,
			showDimEffect,
			isProcessing,
			processBarcode,
			onPrint,
			loadRecentlyModified,
			addToCurrent,
			removeFromCurrent,
			clearCurrentList,
			clearRecentlyScanned,
			openWeigh,
			openItemDetails,
			handleReconnect,
			itemDetailsModalOpen,
			itemDetailsModalItem,
		};
	},
};
</script>
