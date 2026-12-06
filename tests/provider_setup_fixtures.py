"""Owned synthetic metadata/adapters only. No PIA data or network execution."""
import copy
import hashlib

from nexus.management.provider_setup import ProviderSetup, SampleResult, SetupCompletion


class SyntheticLibrary:
    def __init__(self):
        self.versions = {"alpha": "2026.12.06.1", "beta": "2026.12.06.1"}
        self.raw = b"client\ndev tun\nremote sample.synthetic.invalid 1198\nauth-user-pass\n"

    def catalogue(self):
        return [{"id": identity, "name": f"Synthetic {identity.title()}",
                 "version": version, "profile_count": 1}
                for identity, version in self.versions.items()]

    def manifest(self, provider):
        return {"provider_id": provider, "name": f"Synthetic {provider.title()}",
                "version": self.versions[provider], "profile_count": 1,
                "profiles": [{"path": "openvpn/Synthetic/sample.ovpn",
                              "sha256": hashlib.sha256(self.raw).hexdigest()}]}

    def profile(self, provider, path, *, expected_version):
        assert path == "openvpn/Synthetic/sample.ovpn"
        assert expected_version == self.versions[provider]
        return self.raw


def synthetic_factory(accounts):
    async def verify(context):
        return SampleResult(context.attempt_id,
                            "credentials_rejected" if context.password == "reject" else "success", True)

    def finish(context):
        assert context.authorized() and not context.cancelled.is_set()
        return SetupCompletion(context.attempt_id, True)
    return ProviderSetup(SyntheticLibrary(), accounts, verifier=verify, finish=finish, scope="synthetic")
