"""Stage the frontend and upload it to the private S3 origin."""

import argparse
import json
import mimetypes
from pathlib import Path
import shutil
import time

from aws_session import lab_session, stack_outputs

ROOT = Path(__file__).resolve().parent


def stage_frontend(outputs):
    destination = ROOT / ".site"
    destination.mkdir(exist_ok=True)
    for filename in ("index.html", "style.css", "app.js"):
        shutil.copy2(ROOT / "frontend" / filename, destination / filename)
    image_dir = destination / "images"
    image_dir.mkdir(exist_ok=True)
    for filename in ("teclado-mecanico.jpg", "cadeira-gamer.jpg", "headset.jpg"):
        shutil.copy2(ROOT.parent / "images" / filename, image_dir / filename)
    config = {
        "siteUrl": outputs["SiteUrl"],
        "apiUrl": outputs["ApiUrl"],
        "authUrl": outputs["AuthUrl"],
        "clientId": outputs["ClientId"],
    }
    (destination / "config.json").write_text(json.dumps(config), encoding="utf-8")
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack-name", required=True)
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--profile")
    args = parser.parse_args()
    session = lab_session(args.region, args.profile)
    outputs = stack_outputs(session, args.stack_name)
    destination = stage_frontend(outputs)
    s3 = session.client("s3")
    keys = ("index.html", "style.css", "app.js", "config.json",
            "images/teclado-mecanico.jpg", "images/cadeira-gamer.jpg", "images/headset.jpg")
    for key in keys:
        content_type = mimetypes.guess_type(key)[0] or "application/octet-stream"
        cache_control = "no-store" if key == "config.json" else "max-age=300"
        s3.upload_file(str(destination / key), outputs["FrontendBucket"], key, ExtraArgs={
            "ContentType": content_type, "CacheControl": cache_control,
        })
    if "DistributionId" in outputs:
        session.client("cloudfront").create_invalidation(
            DistributionId=outputs["DistributionId"],
            InvalidationBatch={
                "Paths": {"Quantity": 1, "Items": ["/*"]},
                "CallerReference": str(time.time_ns()),
            },
        )
    print("Frontend staged in .site/ and uploaded to the private S3 bucket.")
    print("Site URL:", outputs["SiteUrl"])
    if "DistributionId" not in outputs:
        print("Local mode: python -m http.server 8000 --bind 127.0.0.1 --directory .site")


if __name__ == "__main__":
    main()
