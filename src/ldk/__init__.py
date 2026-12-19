"""Legacy Defuse Kit: the Trust Ledger as a testable, offline Python package.

The Fabric notebooks (``fabric/``) are the production implementation. This package mirrors their
rule-based logic in pandas so that the ledger arithmetic, the reconciliation and the self-tests can run
anywhere, without a Fabric capacity: ``ldk replay`` rebuilds Bronze, Silver and Gold from the generated
legacy data and issues a run certificate.
"""

__version__ = "1.1.0"
