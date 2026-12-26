"""Narrow precondition for validating an unresolved reopen request."""
def review_command_allowed(status, action, *, has_owner, pending_reopen, changes=None, resolved_reasons=()):
    if status in ('OPEN', 'ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'):
        return True
    # Keep the previous solution/attempt intact. Validate existing data only;
    # resolving the reopen review belongs to RESUME_REOPEN/reassign, not VALIDATE.
    return (status == 'RESOLVED' and str(action) == 'VALIDATE' and has_owner
            and pending_reopen and changes is None and not resolved_reasons)
