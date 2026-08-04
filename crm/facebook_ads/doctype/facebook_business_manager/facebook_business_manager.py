# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class FacebookBusinessManager(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		access_token: DF.Password | None
		business_id: DF.Data
		business_name: DF.Data | None
		last_synced_at: DF.Datetime | None
		timezone: DF.Data | None
		vertical: DF.Data | None
		verification_status: DF.Data | None
	# end: auto-generated types

	pass
