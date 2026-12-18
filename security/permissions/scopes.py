from dataclasses import dataclass

@dataclass(frozen=True)
class PermissionGrant:
    principal: str
    resource: str
    actions: frozenset[str]
    expires_at: str | None = None

    def allows(self, principal: str, resource: str, action: str) -> bool:
        return self.principal == principal and self.resource == resource and action in self.actions
