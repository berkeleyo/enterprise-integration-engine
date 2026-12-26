package integration.itsm

import rego.v1

default allow := false

valid_identity if {
	input.principal.authenticated == true
	is_string(input.principal.id)
	input.principal.id != ""
	is_string(input.principal.tenant)
	input.principal.tenant != ""
	input.principal.tenant == input.resource.tenant
}

allow if {
	valid_identity
	input.action == "itsm.search"
	input.resource.system in {"servicenow", "freshservice"}
}

allow if {
	valid_identity
	input.action == "itsm.create_incident"
	input.resource.system in {"servicenow", "freshservice"}
	is_string(input.request_id)
	input.request_id != ""
	input.approval.approved == true
	input.approval.request_id == input.request_id
	input.approval.subject == input.principal.id
	input.approval.tenant == input.principal.tenant
	input.approval.system == input.resource.system
	input.approval.action == input.action
	is_number(input.now_unix)
	is_number(input.approval.expires_at_unix)
	input.approval.expires_at_unix > input.now_unix
}
