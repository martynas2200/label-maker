<template>
	<Dialog v-model="open" :options="{ size: 'xl', title: $t('weight_label') }">
		<template #body-content>
			<div class="space-y-4">
				<div class="grid grid-cols-12 gap-4">
					<div class="col-span-12">
						<label class="block text-sm text-gray-600 mb-1">{{ $t("name") }}</label>
						<Input :value="item.item_name" readonly />
					</div>
					<div v-if="labelTypeOptions.length > 1" class="col-span-12">
						<label class="block text-sm text-gray-600 mb-1">{{
							$t("label_type")
						}}</label>
						<Select
							v-model="selectedLabelType"
							:options="labelTypeOptions"
							:placeholder="$t('label_type')"
							variant="outline"
							class="w-full"
						/>
					</div>
					<div
						v-else-if="!labelTypesLoading && !labelTypeOptions.length"
						class="col-span-12"
					>
						<p class="text-sm text-red-600">
							{{ $t("no_weighted_label_types") }}
						</p>
					</div>
					<div class="col-span-6 sm:col-span-4">
						<label
							class="block text-sm mb-1 transition-colors"
							:class="scaleActive ? 'text-green-600 font-semibold' : 'text-gray-600'"
							>{{ $t("quantity_g_vnt") }}</label
						>
						<div
							class="transition-all rounded-md"
							:class="
								scaleActive
									? 'ring-2 ring-green-500 shadow-md shadow-green-100'
									: ''
							"
						>
							<Input
								v-model="weight"
								type="text"
								inputmode="numeric"
								variant="outline"
								:readonly="scaleActive"
								:class="
									scaleActive
										? 'text-xl font-bold text-green-700 text-center'
										: ''
								"
								@keydown.enter.prevent="print"
							/>
						</div>
					</div>
					<div class="col-span-6 sm:col-span-4">
						<label class="block text-sm text-gray-600 mb-1"
							>{{ $t("price_per") }} {{ item.uom || item.stock_uom }}</label
						>
						<Input v-model="pricePerKg" type="number" step="0.01" disabled="true" />
					</div>
					<div class="col-span-6 sm:col-span-4">
						<label class="block text-sm text-gray-600 mb-1">{{
							$t("total_price")
						}}</label>
						<Input :value="totalPrice.toFixed(2)" readonly />
					</div>
				</div>

				<div class="grid grid-cols-12 gap-4">
					<div class="col-span-12 sm:col-span-6 flex flex-col gap-3">
						<div>
							<label class="block text-sm text-gray-600 mb-1">{{
								$t("expiry_date")
							}}</label>
							<Input v-model="expiryDate" type="date" />
						</div>
						<Checkbox
							v-for="name in labelOptionNames"
							:key="name"
							class="mt-2"
							v-model="optionValues[name]"
							:label="name"
						/>
					</div>
					<div class="col-span-12 sm:col-span-6">
						<div class="grid grid-cols-3 gap-2" v-if="showKeypad">
							<Button
								class="key py-5"
								v-for="n in ['7', '8', '9', '4', '5', '6', '1', '2', '3']"
								:key="n"
								@click="key(n)"
								>{{ n }}</Button
							>
							<Button class="key py-5" @click="key('0')">0</Button>
							<Button class="key py-5" appearance="subtle" @click="key('c')"
								>C</Button
							>
							<Button class="key py-5" appearance="danger" @click="key('d')"
								>⌫</Button
							>
						</div>
						<div v-if="scaleConfigured" class="grid items-center gap-2 text-sm my-2">
							<span
								class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-medium"
								:class="
									scaleReceivedWeight && !scaleDisabled
										? 'bg-green-100 text-green-700'
										: 'bg-gray-100 text-gray-400'
								"
							>
								<template v-if="scaleReceivedWeight">{{
									$t("scale_active")
								}}</template>
								<template v-else>{{ $t("waiting_for_scale") }}</template>
							</span>
							<Checkbox
								v-if="scaleReceivedWeight"
								v-model="scaleDisabled"
								:label="$t('disable_scale')"
							/>
						</div>
					</div>
				</div>
			</div>
		</template>
		<template #actions="{ close }">
			<div class="flex justify-end gap-2">
				<Button @click="close" variant="outline">{{ $t("close") }}</Button>
				<Button
					@click="print"
					:loading="printing"
					:disabled="!canPrint"
					variant="solid"
					theme="blue"
					icon-left="lucide-printer"
					>{{ $t("print") }}
				</Button>
			</div>
		</template>
	</Dialog>
</template>

<script>
import { Dialog, Input, Button, Checkbox, Select } from "frappe-ui";
import { ref, computed, watch, onMounted } from "vue";
import { useI18n } from "vue-i18n";
import { getSettingsService } from "../api/settings";
import { getLabelService } from "../api/labels";
import { TemplatedLabelPrinter } from "./../helpers/labelGenerator";
import { toast } from "./../helpers/toast";
import { useScaleWeight } from "../composables/useScaleWeight";
export default {
	name: "WeightLabelModal",
	components: { Dialog, Input, Button, Checkbox, Select },
	props: {
		modelValue: { type: Boolean, default: false },
		item: { type: Object, required: true },
	},
	emits: ["update:modelValue", "printed"],
	setup(props, { emit }) {
		const settings = getSettingsService();
		const { t, te } = useI18n();
		console.log("WeightLabelModal setup - initial modelValue:", props.modelValue);
		console.log("WeightLabelModal setup - item:", props.item);

		const open = computed({
			get: () => {
				console.log("open getter - modelValue:", props.modelValue);
				return props.modelValue;
			},
			set: (v) => {
				console.log("open setter - emitting update:modelValue:", v);
				emit("update:modelValue", v);
			},
		});
		const weight = ref(""); // grams
		const expiryDate = ref("");
		const printing = ref(false);
		const pricePerKg = ref(props.item.standard_rate || 0);

		// Weighted label types fetched from settings
		const labelTypes = ref([]);
		const selectedLabelType = ref("");
		const labelTypesLoading = ref(false);
		// Named label options come from settings; the checkbox values come from the form
		const labelOptions = ref([]);
		const optionValues = ref({});
		const scaleConfigured = ref(false);

		const weightedLabelTypes = computed(() =>
			(labelTypes.value || []).filter((lt) => Number(lt.weighted) === 1)
		);

		const labelTypeOptions = computed(() =>
			weightedLabelTypes.value.map((lt) => ({
				label: lt.label_name || lt.name,
				value: lt.name,
			}))
		);

		const labelOptionNames = computed(() =>
			(labelOptions.value || [])
				.filter((o) => o.label_type === selectedLabelType.value && o.option_name)
				.map((o) => o.option_name)
		);

		function resetOptionValues() {
			const next = {};
			for (const name of labelOptionNames.value) next[name] = false;
			optionValues.value = next;
		}

		watch(labelOptionNames, resetOptionValues, { immediate: true });

		async function loadLabelTypes() {
			labelTypesLoading.value = true;
			try {
				const [cfg, types] = await Promise.all([
					settings.get().catch(() => ({})),
					getLabelService().getLabelTypes(),
				]);
				labelTypes.value = Array.isArray(types) ? types : [];
				labelOptions.value = Array.isArray(cfg?.label_options) ? cfg.label_options : [];
				scaleConfigured.value = Boolean(String(cfg?.ws_address || "").trim());

				const names = weightedLabelTypes.value.map((lt) => lt.name);
				const preferred = cfg?.default_label_type;
				if (preferred && names.includes(preferred)) {
					selectedLabelType.value = preferred;
				} else if (!names.includes(selectedLabelType.value)) {
					selectedLabelType.value = names[0] || "";
				}
			} catch (e) {
				console.error("Failed to load label types:", e);
				toast({
					title: t("print_failed"),
					text: String(e?.message || e),
					variant: "warning",
				});
			} finally {
				labelTypesLoading.value = false;
			}
		}

		// Determine if we need to convert grams to kg based on stock UOM
		const isKgUom = computed(() => {
			return String(props.item.stock_uom || "")
				.toLowerCase()
				.includes("kg");
		});

		const warnedLarge = ref(false);

		const quantity = computed(() => {
			const g = Number((weight.value || "").replace(/[^0-9]/g, ""));
			const base = isFinite(g) ? (isKgUom.value ? g / 1000 : g) : 0;

			if (base >= 10) {
				if (!warnedLarge.value) {
					warnedLarge.value = true;
					toast({
						title: t("quantity_too_large"),
						text: t("value_is_10_or_more_reset_to_0"),
						variant: "warning",
					});
				}
				return 0;
			} else {
				warnedLarge.value = false;
				return base;
			}
		});
		const canPrint = computed(() => quantity.value > 0 && !!selectedLabelType.value);

		const totalPrice = computed(() => {
			return quantity.value * Number(pricePerKg.value || 0);
		});

		// Scale integration — listens for weight events only while the modal is open
		// and a WebSocket/scale address is configured
		const scaleListening = computed(() => open.value && scaleConfigured.value);
		const { scaleWeight } = useScaleWeight(scaleListening);
		const scaleReceivedWeight = ref(false);
		const scaleDisabled = ref(false);

		// showKeypad: visible when no scale reading has arrived yet, or user has disabled the scale
		const scaleActive = computed(() => scaleReceivedWeight.value && !scaleDisabled.value);
		const showKeypad = computed(() => !scaleActive.value);

		watch(scaleWeight, (g) => {
			if (g !== null && g > 0) {
				scaleReceivedWeight.value = true;
				if (!scaleDisabled.value) {
					// scaleWeight is in grams; store as integer string to match keypad input format
					weight.value = String(Math.round(g));
				}
			}
		});

		function key(k) {
			if (k === "c") {
				weight.value = "";
			} else if (k === "d") {
				weight.value = (weight.value || "").slice(0, -1);
			} else if (/^[0-9]$/.test(k)) {
				weight.value = `${weight.value || ""}${k}`;
			}
		}
		function close() {
			console.log("close() called - setting open to false");
			open.value = false;
		}

		async function print() {
			try {
				printing.value = true;

				let labelType = weightedLabelTypes.value.find(
					(lt) => lt.name === selectedLabelType.value
				);
				if (!labelType) {
					// Selection may be stale (e.g. types changed) — reload once
					await loadLabelTypes();
					labelType = weightedLabelTypes.value.find(
						(lt) => lt.name === selectedLabelType.value
					);
				}
				if (!labelType) throw new Error(t("label_type_not_found"));

				const extraContext = {
					total_price: totalPrice.value,
					weight: quantity.value,
					expiry_date: expiryDate.value || null,
					options: Object.fromEntries(
						labelOptionNames.value.map((name) => [name, !!optionValues.value[name]])
					),
				};

				const printer = new TemplatedLabelPrinter(labelType, [props.item], [extraContext]);
				await printer.print();

				toast({ title: t("label_sent_to_printer"), variant: "success" });
				emit("printed", { item_code: props.item.item_code });
			} catch (e) {
				console.error(e);
				toast({
					title: t("print_failed"),
					text: String(e?.message || e),
					variant: "warning",
				});
			} finally {
				printing.value = false;
			}
		}

		watch(
			open,
			(v) => {
				console.log("watch(open) triggered - new value:", v);
				if (v) {
					// reset per-open
					weight.value = "";
					expiryDate.value = "";
					pricePerKg.value = props.item?.standard_rate || 0;
					scaleReceivedWeight.value = false;
					scaleDisabled.value = false;
					resetOptionValues();
					void loadLabelTypes();
					console.log("open is true - form reset, item:", props.item);
				}
			},
			{ immediate: true }
		);

		// Watch for item changes to update pricePerKg
		watch(
			() => props.item,
			(newItem) => {
				console.log("item changed:", newItem);
				if (open.value) {
					pricePerKg.value = newItem?.standard_rate || 0;
				}
			},
			{ deep: true }
		);

		// Create a computed property for item to ensure reactivity
		const item = computed(() => props.item);

		onMounted(() => {
			console.log("WeightLabelModal mounted");
			console.log("open value:", open.value);
			console.log("item:", props.item);
		});

		return {
			open,
			labelTypes,
			selectedLabelType,
			labelTypesLoading,
			weightedLabelTypes,
			labelTypeOptions,
			labelOptionNames,
			optionValues,
			scaleConfigured,
			loadLabelTypes,
			scaleWeight,
			scaleActive,
			scaleReceivedWeight,
			scaleDisabled,
			weight,
			expiryDate,
			printing,
			settings,
			canPrint,
			showKeypad,
			pricePerKg,
			totalPrice,
			isKgUom,
			quantity,
			key,
			close,
			print,
			item,
		};
	},
};
</script>

<style scoped></style>
