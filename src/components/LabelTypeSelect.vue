<template>
	<div ref="root" class="relative min-w-0 grow sm:min-w-40 sm:grow-0">
		<button
			type="button"
			class="flex min-h-7 w-full items-center gap-2 rounded border border-outline-gray-2 bg-surface-white px-2 text-left text-base text-ink-gray-7 outline-none transition-[background-color,border-color,box-shadow] duration-150 hover:border-outline-gray-3 focus-visible:ring-2 ring-outline-gray-3 data-[placeholder]:text-ink-gray-4"
			:data-placeholder="selectedOption ? undefined : ''"
			:aria-expanded="open"
			aria-haspopup="listbox"
			@click="toggle"
			@keydown.esc="close"
			@keydown.down.prevent="move(1)"
			@keydown.up.prevent="move(-1)"
			@keydown.enter.prevent="selectActive"
			@keydown.space.prevent="selectActive"
		>
			<span class="min-w-0 flex-1 truncate">
				{{ selectedOption ? selectedOption.label : placeholder }}
			</span>
			<FeatherIcon
				name="chevron-down"
				class="size-4 shrink-0 text-ink-gray-4 transition-transform"
				:class="{ 'rotate-180': open }"
				aria-hidden="true"
			/>
		</button>

		<ul
			v-if="open"
			ref="menu"
			role="listbox"
			class="label-type-menu absolute left-0 top-full z-40 mt-1 max-h-[min(18rem,60vh)] w-max min-w-full max-w-[min(20rem,90vw)] overflow-y-auto rounded-lg bg-surface-modal p-1 shadow-2xl ring-1 ring-black ring-opacity-5 focus:outline-none"
		>
			<li
				v-for="(option, index) in options"
				:key="option.value"
				role="option"
				:aria-selected="option.value === modelValue"
				class="flex min-h-7 w-full cursor-pointer select-none items-center gap-2 rounded px-2 py-1.5 text-left text-base text-ink-gray-7 hover:bg-surface-gray-2"
				:class="{
					'bg-surface-gray-3 text-ink-gray-8': option.value === modelValue,
					'bg-surface-gray-2': index === activeIndex && option.value !== modelValue,
				}"
				@mouseenter="activeIndex = index"
				@click="select(option)"
			>
				<span class="min-w-0 flex-1 truncate">{{ option.label }}</span>
				<FeatherIcon
					v-if="option.value === modelValue"
					name="check"
					class="size-4 shrink-0 text-ink-gray-6"
					aria-hidden="true"
				/>
			</li>
		</ul>
	</div>
</template>

<script>
import { FeatherIcon } from "frappe-ui";

export default {
	name: "LabelTypeSelect",
	components: { FeatherIcon },
	props: {
		modelValue: { type: String, default: null },
		options: { type: Array, default: () => [] },
		placeholder: { type: String, default: "" },
	},
	emits: ["update:modelValue"],
	data() {
		return {
			open: false,
			activeIndex: -1,
		};
	},
	computed: {
		selectedOption() {
			return (this.options || []).find((option) => option.value === this.modelValue) || null;
		},
	},
	watch: {
		options() {
			if (this.open) this.open = false;
		},
	},
	mounted() {
		this.onDocumentPointerDown = (event) => {
			if (this.open && this.$refs.root && !this.$refs.root.contains(event.target)) {
				this.close();
			}
		};
		document.addEventListener("pointerdown", this.onDocumentPointerDown);
	},
	beforeUnmount() {
		document.removeEventListener("pointerdown", this.onDocumentPointerDown);
	},
	methods: {
		toggle() {
			if (this.open) {
				this.close();
			} else {
				this.openMenu();
			}
		},
		openMenu() {
			this.open = true;
			this.activeIndex = Math.max(
				0,
				(this.options || []).findIndex((option) => option.value === this.modelValue)
			);
			// Always show the list from the top when opening, regardless of
			// which option is currently selected.
			this.$nextTick(() => {
				if (this.$refs.menu) this.$refs.menu.scrollTop = 0;
			});
		},
		close() {
			this.open = false;
			this.activeIndex = -1;
		},
		move(step) {
			if (!this.open) {
				this.openMenu();
				return;
			}
			const count = (this.options || []).length;
			if (!count) return;
			const next = this.activeIndex + step;
			this.activeIndex = Math.min(count - 1, Math.max(0, next));
			this.$nextTick(() => {
				const menu = this.$refs.menu;
				if (!menu) return;
				const item = menu.children[this.activeIndex];
				if (item) item.scrollIntoView({ block: "nearest" });
			});
		},
		selectActive() {
			if (!this.open) {
				this.openMenu();
				return;
			}
			const option = (this.options || [])[this.activeIndex];
			if (option) this.select(option);
		},
		select(option) {
			if (option.value !== this.modelValue) {
				this.$emit("update:modelValue", option.value);
			}
			this.close();
		},
	},
};
</script>

<style scoped>
.label-type-menu {
	scrollbar-width: thin;
	scrollbar-color: var(--surface-gray-4, #cbd5e1) transparent;
}

.label-type-menu::-webkit-scrollbar {
	width: 6px;
	height: 6px;
}

.label-type-menu::-webkit-scrollbar-thumb {
	background-color: var(--surface-gray-4, #cbd5e1);
	border-radius: 3px;
}

.label-type-menu::-webkit-scrollbar-track {
	background: transparent;
}
</style>
