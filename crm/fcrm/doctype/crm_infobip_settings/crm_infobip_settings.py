# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from crm.integrations.infobip.api import verify_credentials


class CRMInfobipSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		api_key: DF.Password | None
		base_url: DF.Data | None
		enabled: DF.Check
		sms_sender: DF.Data | None
		whatsapp_sender: DF.Data | None
	# end: auto-generated types

	def validate(self):
		if not self.enabled:
			return

		self.base_url = clean_base_url(self.base_url)
		verify_credentials(self.base_url, self.get_password("api_key"))


def clean_base_url(base_url: str) -> str:
	base_url = (base_url or "").strip().rstrip("/")
	for prefix in ("https://", "http://"):
		if base_url.startswith(prefix):
			base_url = base_url[len(prefix) :]
	return base_url
