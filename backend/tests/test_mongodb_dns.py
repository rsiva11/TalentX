"""Verify opt-in DNS setup covers both PyMongo client types."""
import unittest
from unittest.mock import patch

import dns.asyncresolver
import dns.resolver

from app.core.mongodb_dns import configure_mongodb_dns


class MongoDnsConfigurationTests(unittest.TestCase):
    def test_configures_both_resolver_types(self):
        original_sync = dns.resolver.default_resolver
        original_async = dns.asyncresolver.default_resolver
        try:
            configure_mongodb_dns(["1.1.1.1", "8.8.8.8"])
            self.assertEqual(dns.resolver.get_default_resolver().nameservers, ["1.1.1.1", "8.8.8.8"])
            self.assertEqual(dns.asyncresolver.get_default_resolver().nameservers, ["1.1.1.1", "8.8.8.8"])
        finally:
            dns.resolver.default_resolver = original_sync
            dns.asyncresolver.default_resolver = original_async
