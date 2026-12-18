from security.permissions.scopes import PermissionGrant


def test_permission_is_scoped_to_principal_resource_and_action():
    grant = PermissionGrant("worker-a", "asset-1", frozenset({"read", "analyze"}))
    assert grant.allows("worker-a", "asset-1", "analyze")
    assert not grant.allows("worker-a", "asset-2", "analyze")
    assert not grant.allows("worker-b", "asset-1", "analyze")
    assert not grant.allows("worker-a", "asset-1", "delete")
