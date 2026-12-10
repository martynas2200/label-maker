app_name = "label_maker"
app_title = "Label Maker"
app_publisher = "Martynas Miliauskas"
app_description = "Create labels for your Items"
app_email = "labels@ekranas.info"
app_logo_url = "/assets/label_maker/logo.svg"
app_license = "mit"

# This hook is loaded once and cached
_app_logo_url = "/api/method/label_maker.api.logo.app_logo"

add_to_apps_screen = [
	{
		"name": "label_maker",
		"logo": _app_logo_url,
		"title": "Labels",
		"route": "/labels",
	}
]

fixtures = [
	{"dt": "Custom Field", "filters": [["name", "in", ["Item-deposit_package_count"]]]},
	{"dt": "Custom DocPerm", "filters": [["parent", "=", "Item"], ["role", "=", "Label Maker User"]]},
]

after_install = "label_maker.seed.after_install"

jinja = {
	"methods": "label_maker.utils.jinja_methods",
	"filters": "label_maker.utils.jinja_filters",
}

doc_events = {
	"Item Price": {
		"after_insert": "label_maker.events.mark_doctype_for_sync",
		"on_update": "label_maker.events.mark_doctype_for_sync",
		"after_delete": "label_maker.events.mark_doctype_for_sync",
	}
}
