"""Batch 13 core shims — none needed any more.

This file used to (1) replace db._cond_fn so that W*n feat conditions call owner.table_count(),
and (2) give CharaCardEvent.check_feat_range_free a nil default. Both are now handled by the
core itself (db._cond_fn rewrites table_count; CharaCardEvent.__getattr__ returns None for any
unset ivar), so the monkey patches were removed to avoid shadowing the core implementation.
"""
