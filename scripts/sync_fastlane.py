#!/usr/bin/env python3
"""Sync Fastlane metadata (fastlane/metadata/android/<locale>/...) into fdroidserver metadata/<pkg>/<locale>/."""

import argparse
import shutil
from pathlib import Path

TEXT_FILES = ("title.txt", "short_description.txt", "full_description.txt", "video.txt")
IMAGE_FILES = ("icon.png", "featureGraphic.png", "promoGraphic.png", "tvBanner.png")
IMAGE_DIRS = ("phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots", "tvScreenshots", "wearScreenshots")


def sync_fastlane(package_id: str, fastlane_dir: Path, metadata_root: Path) -> int:
    if not fastlane_dir.is_dir():
        raise FileNotFoundError(f"Fastlane directory not found: {fastlane_dir}")

    pkg_dir = metadata_root / package_id
    pkg_dir.mkdir(parents=True, exist_ok=True)
    copied = 0

    for locale_dir in sorted(p for p in fastlane_dir.iterdir() if p.is_dir()):
        dst_locale = pkg_dir / locale_dir.name
        dst_locale.mkdir(parents=True, exist_ok=True)

        for fname in TEXT_FILES:
            src = locale_dir / fname
            if src.is_file():
                shutil.copy2(src, dst_locale / fname)
                copied += 1

        src_changelogs = locale_dir / "changelogs"
        if src_changelogs.is_dir():
            dst_changelogs = dst_locale / "changelogs"
            dst_changelogs.mkdir(parents=True, exist_ok=True)
            for cl in src_changelogs.glob("*.txt"):
                shutil.copy2(cl, dst_changelogs / cl.name)
                copied += 1

        src_images = locale_dir / "images"
        if src_images.is_dir():
            for img in IMAGE_FILES:
                src_img = src_images / img
                if src_img.is_file():
                    shutil.copy2(src_img, dst_locale / img)
                    copied += 1
            for img_dir in IMAGE_DIRS:
                src_sub = src_images / img_dir
                if src_sub.is_dir():
                    dst_sub = dst_locale / img_dir
                    dst_sub.mkdir(parents=True, exist_ok=True)
                    for stale in dst_sub.iterdir():
                        if stale.is_file():
                            stale.unlink()
                    for item in sorted(src_sub.iterdir()):
                        if item.is_file():
                            shutil.copy2(item, dst_sub / item.name)
                            copied += 1
    return copied


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Fastlane metadata into fdroidserver metadata layout.")
    parser.add_argument("--package-id", required=True)
    parser.add_argument("--fastlane-dir", required=True, type=Path)
    parser.add_argument("--metadata-root", required=True, type=Path)
    args = parser.parse_args()

    count = sync_fastlane(args.package_id, args.fastlane_dir, args.metadata_root)
    print(f"Synced {count} Fastlane metadata file(s) for {args.package_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
