"""Platform adapters — the SaaS multi-platform seam (youtube / instagram).

Core logic never hard-codes a platform (CLAUDE.md §5.6); platform specifics live here so the
engine can be repointed at a new platform without touching the pipeline.
"""
