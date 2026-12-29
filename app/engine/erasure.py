from .vault import Vault


def erase(vault: Vault, user: str):
    # History contains only counters and policy labels. Purge it entirely
    # together with consent and mappings in a single DEL / locked pop.
    vault.delete(user)
    return {"status": "erased"}
