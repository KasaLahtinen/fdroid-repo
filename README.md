# nekrodomos.eu F-Droid Repository

Self-hosted multi-app F-Droid repository published at **`https://fdroid.nekrodomos.eu/repo`** via GitHub Pages (`gh-pages`).

## 1. Initial Setup Checklist

1. **Create GitHub Repository:** Create `KasaLahtinen/fdroid-repo` on GitHub and push this directory to `main`.
2. **Configure DNS:** Add a `CNAME` record for `fdroid.nekrodomos.eu` pointing to `kasalahtinen.github.io`.
3. **Enable GitHub Pages:** In `KasaLahtinen/fdroid-repo` → *Settings → Pages*, set Source to **Deploy from a branch** (`gh-pages` / `/ (root)`), custom domain `fdroid.nekrodomos.eu`, and enable **Enforce HTTPS**.
4. **Generate Keystores (outside git):** From `Hexagon-Shooter`, run:
   ```bash
   ./scripts/dev/generate_keystores.sh
   ```
   Follow the generated `secrets-summary.txt` to set:
   - `KasaLahtinen/fdroid-repo` secrets: `FDROID_KEYSTORE_B64`, `FDROID_KEYSTORE_PASS`, `FDROID_KEY_ALIAS`, `FDROID_KEY_PASS`
   - `KasaLahtinen/Hexagon-Shooter` secrets: `ANDROID_RELEASE_KEYSTORE_B64`, `ANDROID_RELEASE_KEYSTORE_PASS`, `ANDROID_RELEASE_KEY_ALIAS`, `ANDROID_RELEASE_KEY_PASS`, plus `FDROID_DISPATCH_TOKEN` (a GitHub fine-grained PAT with **Contents: Read & Write** on `KasaLahtinen/fdroid-repo`).
5. **Trigger First Release:** Push a SemVer tag on `Hexagon-Shooter` (e.g. `git tag v0.1.0 && git push origin v0.1.0`).

## 2. Adding Future `nekrodomos.eu` Apps

1. Add `metadata/<applicationId>.yml` to this repository.
2. Ensure the source app repo has `fastlane/metadata/android/en-US/` and a release workflow that sends a `repository_dispatch` (`publish-apk`) event to `KasaLahtinen/fdroid-repo` with `source_repo`, `package_id`, `tag`, and `apk_assets`.
