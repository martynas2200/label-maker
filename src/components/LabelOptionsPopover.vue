<template>
	<Popover v-if="options.length" placement="bottom-end" :offset="8" :collision-padding="8">
		<template #target="{ togglePopover }">
			<Button
				size="sm"
				variant="outline"
				icon-left="lucide-sliders-horizontal"
				:title="$t('label_options')"
				:aria-label="$t('label_options')"
				@click="togglePopover"
			>
				<span class="hidden sm:inline">{{ $t("label_options") }}</span>
				<span
					v-if="enabledCount"
					class="ml-1 inline-flex items-center justify-center rounded-full bg-gray-900 px-1.5 text-xs font-semibold text-white"
				>
					{{ enabledCount }}
				</span>
			</Button>
		</template>
		<template #body-main>
			<div class="w-64 space-y-0.5 p-2">
				<div class="px-2.5 pb-1 text-sm font-medium text-gray-700">
					{{ $t("label_options") }}
				</div>
				<Checkbox
					v-for="name in options"
					:key="name"
					padding
					:model-value="!!modelValue[name]"
					:label="name"
					@update:model-value="(value) => setOption(name, value)"
				/>
			</div>
		</template>
	</Popover>
</template>

<script>
import { Button, Checkbox, Popover } from "frappe-ui";

export default {
	name: "LabelOptionsPopover",
	components: { Button, Checkbox, Popover },
	props: {
		/** Option names configured for the currently selected label type. */
		options: { type: Array, default: () => [] },
		/** Current checkbox state, keyed by option name. */
		modelValue: { type: Object, default: () => ({}) },
	},
	emits: ["update:modelValue"],
	computed: {
		enabledCount() {
			return this.options.filter((name) => !!this.modelValue[name]).length;
		},
	},
	methods: {
		setOption(name, value) {
			this.$emit("update:modelValue", {
				...this.modelValue,
				[name]: !!value,
			});
		},
	},
};
</script>
