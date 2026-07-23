# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import re

import frappe
import requests
from frappe import _

REQUEST_TIMEOUT = 20
ALLOWED_ROLES = ["System Manager", "Sales Manager", "Sales User"]


@frappe.whitelist()
def is_infobip_enabled():
	return bool(frappe.db.get_single_value("CRM Infobip Settings", "enabled"))


@frappe.whitelist()
def send_sms(to: str, message: str, sender: str | None = None):
	"""Send an SMS through Infobip to the given number."""
	frappe.only_for(ALLOWED_ROLES)
	settings = get_settings()
	sender = sender or settings.sms_sender

	if not sender:
		frappe.throw(_("Please set a default SMS sender in Infobip settings."))

	payload = {
		"messages": [
			{
				"destinations": [{"to": clean_number(to)}],
				"from": sender,
				"text": message,
			}
		]
	}
	return post(settings, "/sms/2/text/advanced", payload)


@frappe.whitelist()
def send_whatsapp_message(to: str, message: str, sender: str | None = None):
	"""Send a WhatsApp text message through Infobip to the given number."""
	frappe.only_for(ALLOWED_ROLES)
	settings = get_settings()
	sender = sender or settings.whatsapp_sender

	if not sender:
		frappe.throw(_("Please set a WhatsApp sender in Infobip settings."))

	payload = {
		"from": clean_number(sender),
		"to": clean_number(to),
		"content": {"text": message},
	}
	return post(settings, "/whatsapp/1/message/text", payload)


@frappe.whitelist()
def send_whatsapp_template(
	to: str,
	template_name: str,
	language: str = "pt_BR",
	placeholders: list | None = None,
	sender: str | None = None,
):
	"""Send a pre-approved WhatsApp template message through Infobip."""
	frappe.only_for(ALLOWED_ROLES)
	settings = get_settings()
	sender = sender or settings.whatsapp_sender

	if not sender:
		frappe.throw(_("Please set a WhatsApp sender in Infobip settings."))

	if isinstance(placeholders, str):
		placeholders = frappe.parse_json(placeholders)

	payload = {
		"messages": [
			{
				"from": clean_number(sender),
				"to": clean_number(to),
				"content": {
					"templateName": template_name,
					"templateData": {"body": {"placeholders": placeholders or []}},
					"language": language,
				},
			}
		]
	}
	return post(settings, "/whatsapp/1/message/template", payload)


def verify_credentials(base_url: str, api_key: str):
	"""Check that the base URL is reachable and the API key is accepted by Infobip."""
	if not base_url or not api_key:
		frappe.throw(_("Please enter the Infobip base URL and API key."))

	try:
		response = requests.get(
			f"https://{base_url}/sms/3/logs",
			headers=get_headers(api_key),
			params={"limit": 1},
			timeout=REQUEST_TIMEOUT,
		)
	except requests.exceptions.RequestException:
		frappe.throw(
			_("Could not reach {0}. Please check the base URL.").format(base_url),
			title=_("Connection failed"),
		)

	if response.status_code == 401:
		frappe.throw(_("Infobip rejected the API key."), title=_("Invalid credentials"))


def get_settings():
	settings = frappe.get_cached_doc("CRM Infobip Settings")
	if not settings.enabled:
		frappe.throw(_("Infobip integration is not enabled."))
	return settings


def get_headers(api_key: str) -> dict:
	return {
		"Authorization": f"App {api_key}",
		"Content-Type": "application/json",
		"Accept": "application/json",
	}


def post(settings, path: str, payload: dict):
	try:
		response = requests.post(
			f"https://{settings.base_url}{path}",
			headers=get_headers(settings.get_password("api_key")),
			json=payload,
			timeout=REQUEST_TIMEOUT,
		)
	except requests.exceptions.RequestException:
		frappe.log_error(title="Infobip request failed", message=frappe.get_traceback())
		frappe.throw(_("Could not reach Infobip. Please try again."), title=_("Connection failed"))

	if response.status_code >= 400:
		frappe.log_error(title="Infobip API error", message=f"{path}\n{response.status_code}\n{response.text}")
		frappe.throw(get_error_message(response), title=_("Infobip error"))

	return response.json()


def get_error_message(response) -> str:
	try:
		exception = response.json()["requestError"]["serviceException"]
		return exception.get("text") or exception.get("messageId") or response.text
	except Exception:
		return _("Infobip returned an error ({0}).").format(response.status_code)


def clean_number(number: str) -> str:
	return re.sub(r"[^\d]", "", number or "")
