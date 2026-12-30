"""Opt-in SRV DNS resolver configuration for PyMongo on affected hosts.

The dnspython resolver affects MongoDB SRV/TXT discovery, not MongoDB TLS,
credentials or replica-set validation. This is an explicit application setting,
never an automatic fallback to arbitrary public DNS.
"""
from __future__ import annotations

import dns.asyncresolver
import dns.resolver


def configure_mongodb_dns(nameservers: list[str]) -> None:
    """Set both sync and async dnspython resolvers before MongoClient setup."""
    sync = dns.resolver.Resolver(configure=False)
    sync.nameservers = list(nameservers)
    sync.timeout = 3
    sync.lifetime = 10

    asynchronous = dns.asyncresolver.Resolver(configure=False)
    asynchronous.nameservers = list(nameservers)
    asynchronous.timeout = 3
    asynchronous.lifetime = 10

    dns.resolver.default_resolver = sync
    dns.asyncresolver.default_resolver = asynchronous
