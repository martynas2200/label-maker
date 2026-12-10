from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import strip_html

# Disable caching to avoid sharing CSRF tokens
no_cache = True


def get_context(context):
	"""Add CSRF token and other context to the page"""
	# Only allow logged-in users
	if frappe.session.user == "Guest":
		frappe.redirect(f"/login?{urlencode({'redirect-to': frappe.request.path})}")
		return

	csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()
	context.csrf_token = csrf_token
	context.user = frappe.session.user

	navbar_settings = frappe.get_single("Navbar Settings")
	context.brand_logo = navbar_settings.app_logo
	context.announcement_widget = get_announcement_content(navbar_settings.announcement_widget)
	context.announcement_widget_color = navbar_settings.announcement_widget_color
	context.dismissible_announcement_widget = bool(navbar_settings.dismissible_announcement_widget)

	return context


def get_announcement_content(announcement_widget):
	"""Return the announcement HTML, or None when it holds no real content."""
	value = announcement_widget or ""
	has_text_content = strip_html(value).strip()
	has_image = "<img" in value
	return announcement_widget if (has_text_content or has_image) else None
