# Maintaining Ashe’s workbench

GitHub displays [README.md](README.md) on the profile. The two illustrations are self-contained SVGs, so the page can show them directly.

## Lain’s transmissions

Edit the six message groups in [assets/lain.svg](assets/lain.svg) and the matching transcript in the README together. Each group has its own caption, line breaks and position in the rotation. Omnikeep goes first and remains visible when the visitor enables reduced motion. Leave enough time to read each transmission on a phone. The current interval is seven seconds.

Lain’s original idle loop runs independently of the messages. Its twelve 145 ms frames reuse three distinct PNGs from the desktop pet. The source links and frame mapping are in the SVG metadata. The artwork has its own [credit and usage notice](https://github.com/ash3-e/lain-pet/blob/main/NOTICE.md).

## Refreshing the contribution scope

[The generator](scripts/contribution_scope.py) reads the account’s public GitHub calendar from January 1, 2026 through the current UTC date. Each point is one day. The height is its contribution count, and the moving glow follows the trace. The latest day can change as GitHub records activity.

The [refresh workflow](.github/workflows/contribution-scope.yml) is scheduled for 04:17 UTC each day and can also be started under **Actions → Refresh contribution oscilloscope → Run workflow**. It updates the desktop and mobile SVGs and the [daily counts table](assets/contributions.md) together when their contents change.

To regenerate the same files from the repository root with Python 3.10 or later, run this command and inspect the changed files.

```sh
python3 scripts/contribution_scope.py ash3-e
git diff --stat -- assets/contributions.svg assets/contributions-mobile.svg assets/contributions.md
```

For a reproducible comparison, add `--through YYYY-MM-DD` with a date from January 1, 2026 onward. If the generator reports a missing count, check that day on GitHub and retry the refresh. It requires an exact count for every date in the requested range.

## Checking a change

Preview the README at desktop width and below 600 pixels. The narrow view should select the mobile scope. Compare a peak and a flat stretch with the counts table, then enable the operating system’s reduced-motion setting and reload. Lain should stay on Omnikeep and the scope should show a stationary trace.
