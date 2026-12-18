# Phone interface boundary

The phone interface is intentionally a client, not a second source of truth. It should call a future authenticated local/API service and must not contain signing private keys. No mobile app is implemented in v0.1.
