# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

"""API for managing Facebook Ads Business Managers.

Reuses the Graph API helpers already present in the lead syncing module so the
whole app talks to a single, versioned Graph API base URL.
"""

import frappe
from frappe.integrations.utils import make_get_request, make_post_request

from crm.lead_syncing.doctype.lead_sync_source.facebook import get_fb_graph_api_url

BUSINESS_DOCTYPE = "Facebook Business Manager"
AD_ACCOUNT_DOCTYPE = "Facebook Ad Account"

# Fields requested from the Graph API for each ad account.
AD_ACCOUNT_FIELDS = "id,name,account_status,currency,amount_spent,spend_cap,balance"
# Edges under a business that hold ad accounts.
AD_ACCOUNT_EDGES = ("owned_ad_accounts", "client_ad_accounts")


def _get_token(business_id: str) -> str:
	"""Return the (decrypted) access token stored for a Business Manager."""
	if not business_id:
		frappe.throw(frappe._("Business Manager is required"))

	if not frappe.db.exists(BUSINESS_DOCTYPE, business_id):
		frappe.throw(frappe._("Business Manager {0} not found").format(business_id))

	token = frappe.get_doc(BUSINESS_DOCTYPE, business_id).get_password(
		"access_token", raise_exception=False
	)
	if not token:
		frappe.throw(frappe._("No access token stored for this Business Manager"))

	return token


def _graph_post(url: str, payload: dict) -> dict:
	"""POST to the Graph API, surfacing a readable error on failure."""
	try:
		return make_post_request(url, data=payload)
	except Exception as e:
		frappe.log_error(title="Facebook Ads API error", message=frappe.get_traceback(with_context=True))
		frappe.throw(
			frappe._("Facebook API request failed: {0}").format(str(e)),
			title=frappe._("Facebook API error"),
		)


def _upsert_business(business: dict, access_token: str) -> None:
	values = {
		"business_name": business.get("name"),
		"access_token": access_token,
		"verification_status": business.get("verification_status"),
		"timezone": business.get("timezone_id"),
		"vertical": business.get("vertical"),
	}

	if frappe.db.exists(BUSINESS_DOCTYPE, business["id"]):
		doc = frappe.get_doc(BUSINESS_DOCTYPE, business["id"])
		doc.update(values)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": BUSINESS_DOCTYPE,
				"business_id": business["id"],
				**values,
			}
		).insert(ignore_permissions=True)


def _upsert_ad_account(account: dict, business_id: str) -> None:
	values = {
		"account_name": account.get("name"),
		"business": business_id,
		"account_status": frappe.as_json(account.get("account_status"))
		if isinstance(account.get("account_status"), (list, dict))
		else account.get("account_status"),
		"currency": account.get("currency"),
		"amount_spent": account.get("amount_spent"),
		"spend_cap": account.get("spend_cap"),
		"balance": account.get("balance"),
	}

	if frappe.db.exists(AD_ACCOUNT_DOCTYPE, account["id"]):
		doc = frappe.get_doc(AD_ACCOUNT_DOCTYPE, account["id"])
		doc.update(values)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": AD_ACCOUNT_DOCTYPE,
				"ad_account_id": account["id"],
				**values,
			}
		).insert(ignore_permissions=True)


@frappe.whitelist()
def import_businesses(access_token: str) -> list[dict]:
	"""Import every Business Manager the access token can reach into the CRM."""
	if not access_token:
		frappe.throw(frappe._("Access token is required"))

	url = get_fb_graph_api_url("/me/businesses")
	params = {
		"access_token": access_token,
		"fields": "id,name,verification_status,timezone_id,vertical",
		"limit": 200,
	}
	businesses = make_get_request(url, params=params).get("data", [])

	if not businesses:
		frappe.throw(
			frappe._(
				"No Business Managers found for this access token. "
				"Make sure it has the 'business_management' permission."
			)
		)

	for business in businesses:
		_upsert_business(business, access_token)

	return [{"business_id": b["id"], "business_name": b.get("name")} for b in businesses]


@frappe.whitelist()
def sync_business(business_id: str) -> dict:
	"""Fetch and store the ad accounts (owned + client) of a Business Manager."""
	token = _get_token(business_id)

	count = 0
	for edge in AD_ACCOUNT_EDGES:
		url = get_fb_graph_api_url(f"/{business_id}/{edge}")
		params = {"access_token": token, "fields": AD_ACCOUNT_FIELDS, "limit": 200}
		accounts = make_get_request(url, params=params).get("data", [])
		for account in accounts:
			_upsert_ad_account(account, business_id)
			count += 1

	frappe.db.set_value(BUSINESS_DOCTYPE, business_id, "last_synced_at", frappe.utils.now())

	return {"business_id": business_id, "count": count}


@frappe.whitelist()
def get_spend(ad_account_id: str, date_preset: str = "last_30d") -> dict:
	"""Return the spend of an ad account for a Graph API date preset."""
	business_id = frappe.db.get_value(AD_ACCOUNT_DOCTYPE, ad_account_id, "business")
	token = _get_token(business_id)

	url = get_fb_graph_api_url(f"/{ad_account_id}/insights")
	params = {"access_token": token, "fields": "spend", "date_preset": date_preset}
	data = make_get_request(url, params=params).get("data", [])
	spend = data[0].get("spend") if data else "0"

	return {"ad_account_id": ad_account_id, "date_preset": date_preset, "spend": spend}


@frappe.whitelist()
def rename_business(business_id: str, name: str) -> dict:
	"""Rename a Business Manager on Facebook and mirror the change locally."""
	if not name:
		frappe.throw(frappe._("A new name is required"))

	token = _get_token(business_id)
	_graph_post(get_fb_graph_api_url(f"/{business_id}"), {"access_token": token, "name": name})
	frappe.db.set_value(BUSINESS_DOCTYPE, business_id, "business_name", name)

	return {"business_id": business_id, "name": name}


@frappe.whitelist()
def update_business_info(
	business_id: str, timezone_id: str | None = None, vertical: str | None = None
) -> dict:
	"""Update editable Business Manager fields on Facebook and locally."""
	token = _get_token(business_id)

	payload = {"access_token": token}
	local = {}
	if timezone_id not in (None, ""):
		payload["timezone_id"] = timezone_id
		local["timezone"] = timezone_id
	if vertical not in (None, ""):
		payload["vertical"] = vertical
		local["vertical"] = vertical

	if len(payload) == 1:
		frappe.throw(frappe._("Nothing to update"))

	_graph_post(get_fb_graph_api_url(f"/{business_id}"), payload)
	frappe.db.set_value(BUSINESS_DOCTYPE, business_id, local)

	return {"business_id": business_id, **local}


@frappe.whitelist()
def rename_ad_account(ad_account_id: str, name: str) -> dict:
	"""Rename an ad account on Facebook and mirror the change locally."""
	if not name:
		frappe.throw(frappe._("A new name is required"))

	business_id = frappe.db.get_value(AD_ACCOUNT_DOCTYPE, ad_account_id, "business")
	token = _get_token(business_id)
	_graph_post(get_fb_graph_api_url(f"/{ad_account_id}"), {"access_token": token, "name": name})
	frappe.db.set_value(AD_ACCOUNT_DOCTYPE, ad_account_id, "account_name", name)

	return {"ad_account_id": ad_account_id, "name": name}
