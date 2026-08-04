# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class FacebookAdAccount(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		account_name: DF.Data | None
		account_status: DF.Data | None
		ad_account_id: DF.Data
		amount_spent: DF.Data | None
		balance: DF.Data | None
		business: DF.Link | None
		currency: DF.Data | None
		spend_cap: DF.Data | None
	# end: auto-generated types

	pass
