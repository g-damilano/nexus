"""Exact versioned qualification binding over the frozen derived-startup recipe.

No product function is overridden. Only inputs/pins and stricter subnet proof
are changed; all original auth/persistence/cleanup oracles remain.
"""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "compose-port-startup-v1"
SUBNET = "10.254.253.0/28"
SOURCE = "f287d88a2848b1ea112a8753182fa0d12a3bc1e0"
WRAPPER_SHA = "f5e48b19c8e473cf2a019028dd56fa86565b594893d1eec4ae0fd5879331e8c6"
GENERATOR_SHA = "02105c7d93d84b39dfe4ecbda83647f9e9b6f2cd949c8f8992761464b15eb3f5"


def replace_once(text, before, after):
    assert text.count(before) == 1, "Frozen adaptation count changed"
    return text.replace(before, after, 1)


raw = (OLD / "fixture_lifecycle.ps1").read_bytes()
assert sha256(raw).hexdigest() == "dd76f585b3f5f1be334174759e747a7920ae1f3d70d0172f9ea214f97c4b37a2"
helper = raw.decode()
helper = replace_once(helper, r"G:\NexusQualification\compose-port-startup-private-v3",
                      r"G:\NexusQualification\compose-port-startup-subnet-private-v1")
load_subnet_guards = r'''
    $wrapper = Join-Path $Root 'derived/Start-NexusComposeCandidate.ps1'
    Assert-NexusCandidate ((Get-FileHash -LiteralPath $wrapper -Algorithm SHA256).Hash.ToLowerInvariant() -ceq
        'f5e48b19c8e473cf2a019028dd56fa86565b594893d1eec4ae0fd5879331e8c6') 'fixture_compose_source_rejected'
    $tokens=$null; $errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($wrapper,[ref]$tokens,[ref]$errors)
    Assert-NexusCandidate ($errors.Count -eq 0) 'fixture_compose_parse_rejected'
    foreach($functionName in @('Get-NexusComposeSubnet','Assert-NexusComposeSubnetBinding')) {
        $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and
            $n.Name -ceq $functionName},$true))
        Assert-NexusCandidate ($nodes.Count -eq 1) 'fixture_subnet_function_rejected'
        . ([scriptblock]::Create($nodes[0].Extent.Text))
    }
    [void](Get-NexusComposeSubnet '10.254.253.0/28')
'''
helper = replace_once(helper, "    $script:NexusEventBuffer = New-Object Collections.Generic.List[object]\n",
                      "    $script:NexusEventBuffer = New-Object Collections.Generic.List[object]\n" + load_subnet_guards)
helper = replace_once(helper, "    $network = Get-NexusDockerObject 'network' $plan.network\n",
                      "    $network = Get-NexusDockerObject 'network' $plan.network\n"
                      "    Assert-NexusComposeSubnetBinding $network '10.254.253.0/28'\n")
helper = replace_once(helper, "$consent[0].plan.volume -ceq $plan.volume -and $consent[0].plan.port -eq 18898 -and",
                      "$consent[0].plan.volume -ceq $plan.volume -and $consent[0].plan.port -eq 18898 -and\n"
                      "        $consent[0].plan.network_subnet -ceq '10.254.253.0/28' -and")
NEW_HELPER = helper.encode()

raw = (OLD / "replay.py").read_bytes()
assert sha256(raw).hexdigest() == "10756860e76065be2507f61c2d551632da3a2fc2365600497eb529792b7d8f9c"
text = raw.decode()
text = replace_once(text, 'BASE = "9426ad56dab5672830cdeffb1781c7e642a54cea"', f'BASE = "{SOURCE}"')
text = replace_once(text, 'OUTPUT = Path("G:/NexusQualification/compose-port-startup-private-v3")',
                    'OUTPUT = Path("G:/NexusQualification/compose-port-startup-subnet-private-v1")')
text = replace_once(text, '"bb7dd4853f83e0aba10701294bd810f5721efea86d4a18a14224ade835a2ef48"', f'"{WRAPPER_SHA}"')
text = replace_once(text, '"f74ec120366228c88b19b8f2bba546e382f6c6402799d8293173fa21400404ac"', f'"{GENERATOR_SHA}"')
text = replace_once(text, 'instance + "-state", 18841, json.loads(ARTIFACT.read_bytes())["source_commit"])',
                    'instance + "-state", 18841, json.loads(ARTIFACT.read_bytes())["source_commit"], network_subnet=SUBNET)')
text = replace_once(text, 'and dry["plan"]["url"] == ORIGIN and dry["plan"]["image"] == IMAGE, "derived_dry_mismatch")',
                    'and dry["plan"]["url"] == ORIGIN and dry["plan"]["image"] == IMAGE\n'
                    '                and dry["plan"]["network_subnet"] == SUBNET, "derived_dry_mismatch")')
assert text.count('(HERE / "fixture_lifecycle.ps1").read_bytes()') == 2
text = text.replace('(HERE / "fixture_lifecycle.ps1").read_bytes()', "NEW_HELPER")
text = replace_once(text,
    '''require(created == [[kind, "create", "--label", "nexus.bundle.image=" + IMAGE,
                                 "--label", "nexus.qualification.session=" + self.nonce, name]], "fresh_resource_create_sequence")''',
    '''require(created == [[kind, "create", "--label", "nexus.bundle.image=" + IMAGE,
                                 "--label", "nexus.qualification.session=" + self.nonce] +
                                (["--subnet", SUBNET] if kind == "network" else []) + [name]],
                    "fresh_resource_create_sequence")''')
text = replace_once(text, 'self.public.update(status="PASS_SCOPED", phase="complete", http_assertions=19,',
                    'self.public.update(status="PASS_SCOPED", phase="complete", http_assertions=19,\n'
                    '                           explicit_subnet_verified=SUBNET,')

# AST/native helper source is reconstructed deterministically from pinned inputs.
# It is written only into the new private preparation root by the original code.
print_hashes = False
if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--binding-inspection"]:
        compile(text, "<bound-derived-startup>", "exec")
        print("BINDING_INSPECTION_PASS", sha256(text.encode()).hexdigest(), sha256(NEW_HELPER).hexdigest())
        print_hashes = True
    if not print_hashes:
        exec(compile(text, __file__, "exec"), {
            "__name__": "__main__", "__file__": __file__,
            "SUBNET": SUBNET, "NEW_HELPER": NEW_HELPER,
        })
