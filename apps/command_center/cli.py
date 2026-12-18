from __future__ import annotations
import argparse
import json
from pathlib import Path
from core.provenance.workflow import ProvenanceWorkflow
from core.receipt.service import verify_receipt, verify_asset_against_receipt
from security.identity.identity import local_identity


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hakumadi", description="HAKUMADI local creator-asset provenance core")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Initialize local registry and signing identity")
    init.add_argument("--home", default="./var")
    ingest = sub.add_parser("ingest", help="Preserve, fingerprint, register, and attest an asset")
    ingest.add_argument("source")
    ingest.add_argument("--home", default="./var")
    verify = sub.add_parser("verify", help="Verify receipt signature; optionally verify an asset file")
    verify.add_argument("receipt")
    verify.add_argument("--asset")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "init":
        home = Path(args.home)
        workflow = ProvenanceWorkflow(home)
        identity = local_identity(str(workflow.keys))
        print(json.dumps({"initialized": True, "home": str(home.resolve()), "identity": identity}, indent=2))
    elif args.command == "ingest":
        result = ProvenanceWorkflow(args.home).ingest(args.source)
        print(json.dumps({"status": "SUCCESS", "asset": result["asset"], "receipt_path": result["receipt_path"]}, indent=2))
    elif args.command == "verify":
        result = verify_asset_against_receipt(args.asset, args.receipt) if args.asset else verify_receipt(args.receipt)
        print(json.dumps(result, indent=2))
        if not result["valid"]:
            raise SystemExit(1)

if __name__ == "__main__":
    main()
