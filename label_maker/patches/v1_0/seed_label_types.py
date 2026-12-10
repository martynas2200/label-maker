"""Seed the example Label Types on sites that were installed before they became
seed-once data. Idempotent: labels that already exist are left untouched."""

from label_maker.seed import seed_label_types


def execute():
	seed_label_types()
