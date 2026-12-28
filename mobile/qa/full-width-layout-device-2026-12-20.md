# Wider mobile layout — signed phone build

Application source: `2f0a724b89f35379ee9aca444fa07f41e92c856a` (mobile-only), based on main `2157f7841401af9aa50a8ddd0498a46260ebf75c`.

The shared telephone workspace frame is borderless with no extra inner padding; pages retain a 12-point outside gutter. Desktop colors/typography remain. Workflow steps are available through a 44-point disclosure. Portfolio/Admin remove redundant page padding. The broker table uses flexible columns rather than a fixed minimum-width horizontal scroller.

## Measured Build validation

- TypeScript passed; 111 mobile tests passed.
- Expo lint: 0 errors / 80 existing warnings.
- Web, iOS and Android Expo exports passed.
- Native signed Release build and strict codesign passed.
- Installed and launched on the connected physical iPhone 17 Pro, iOS27.2.1.
- JS bundle SHA256: `8030f8406abc04a683d443c8f60f402b9b215f561f385cb01d22e99742901026`.
- Native version remains 1.0.0 (build 1), development-signed with the existing Personal Team push exclusion.
- Live Device Hub observation: existing session retained; broad Portfolio content and compact workspace intro visible. Main card outside margin is 12 points; Live/Paper controls now fit beside the heading.
- Actual broker rows on phone: user-guided scroll observed after installation. Asset, Quantity and Value headers and complete row values are visible simultaneously, without horizontal scrolling. Longer asset labels wrap within their column rather than clipping. This confirms these existing holdings on this physical portrait viewport, not every possible asset/value or landscape/text scale.

Independent local UI results are preserved separately in `full-width-layout-local-2026-12-20.md` (source report SHA256 `2d4f0a5aa2012f44187bf01fc7e2fb516470b93181377d3f7fea1ed2725116f5`). General layout on 320/390 passed; missing local Live holdings and native safe-area are explicit gaps in that report.

This change does not update the backend, frontend website, FINN action contracts or production runtime. No main merge or deployment is part of this local mobile followup; the separate FINN release freeze remains respected.
