import argparse
import json
import sys
from pathlib import Path
from sitemap import inspect, generate, MAX_BYTES

def main():
    p=argparse.ArgumentParser(description="Inspect Blogger sitemaps and make reviewed URL-set XML.")
    p.add_argument("file",type=Path)
    p.add_argument("--origin",required=True)
    p.add_argument("--mode",choices=["xml","list"],default="xml")
    p.add_argument("--output",type=Path,help="Optional new XML output file; never overwrites an existing file")
    a=p.parse_args()
    try:
        with a.file.open("rb") as stream:
            report=inspect(stream.read(MAX_BYTES+1),a.origin,a.mode)
        print(json.dumps(report,indent=2))
        if a.output:
            data=generate(report)
            with a.output.open("xb") as stream:
                stream.write(data)
        return int(bool(report["errors"]))
    except (OSError,ValueError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
