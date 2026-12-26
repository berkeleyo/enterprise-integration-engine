package integration.itsm_test

import data.integration.itsm
import rego.v1

read_request := {
	"principal": {"id": "agent-a", "tenant": "tenant-a", "authenticated": true},
	"action": "itsm.search",
	"resource": {"tenant": "tenant-a", "system": "servicenow"},
}

write_request := object.union(read_request, {
	"action": "itsm.create_incident",
	"request_id": "request-1",
	"now_unix": 1000,
	"approval": {
		"approved": true,
		"request_id": "request-1",
		"subject": "agent-a",
		"tenant": "tenant-a",
		"system": "servicenow",
		"action": "itsm.create_incident",
		"expires_at_unix": 1100,
	},
})

test_same_tenant_read_allowed if {
	itsm.allow with input as read_request
}

test_approved_scoped_write_allowed if {
	itsm.allow with input as write_request
}

test_write_without_approval_denied if {
	not itsm.allow with input as object.remove(write_request, {"approval"})
}

test_cross_tenant_denied if {
	request := object.union(read_request, {"resource": {"tenant": "tenant-b", "system": "servicenow"}})
	not itsm.allow with input as request
}

test_unauthenticated_denied if {
	principal := object.union(read_request.principal, {"authenticated": false})
	not itsm.allow with input as object.union(read_request, {"principal": principal})
}

test_wrong_approval_binding_denied if {
	every key, value in {
		"request_id": "other-request",
		"subject": "other-agent",
		"tenant": "tenant-b",
		"system": "freshservice",
		"action": "itsm.search",
	} {
		approval := object.union(write_request.approval, {key: value})
		not itsm.allow with input as object.union(write_request, {"approval": approval})
	}
}

test_expired_and_malformed_approval_denied if {
	every expiry in [1000, 999, "1100", null] {
		approval := object.union(write_request.approval, {"expires_at_unix": expiry})
		not itsm.allow with input as object.union(write_request, {"approval": approval})
	}
}

test_invalid_clock_or_unapproved_denied if {
	every now in ["1000", null] {
		not itsm.allow with input as object.union(write_request, {"now_unix": now})
	}
	approval := object.union(write_request.approval, {"approved": false})
	not itsm.allow with input as object.union(write_request, {"approval": approval})
}

test_unknown_system_and_action_denied if {
	not itsm.allow with input as object.union(read_request, {"action": "itsm.delete"})
	not itsm.allow with input as object.union(read_request, {"resource": {"tenant": "tenant-a", "system": "other"}})
}

test_missing_identity_denied if {
	not itsm.allow with input as object.remove(read_request, {"principal"})
}
