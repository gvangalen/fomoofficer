# PR1806 authorized client release and iPhone installation

User explicitly requests final checks, merge/deploy PR1806, and the newest signed build installed on the connected iPhone. Final candidate fa93a261cfb06a36283fc437fab479acdb472e60 adds only tracked iOS buildNumber4→5 to independently reviewed functional UI source d8bc76544fb45689f285dcf1176289934ffc89f9. Bundle identifier/team, backend, Ops, workflows, chat/diagnostic code and safety boundaries remain unchanged from main20539c33345bed57cce20f1d008d968e206531d1. Existing source/layout and13cash/preference QA, fullmobiletestchat/platformbundles and webgates are retained.

## Required checks

All5 final exactPRCI, all5 mainCI, latest successfulAutoDeploy and public backend/frontend HTTP200 with matching deployedSHA. Independent QA reviews the final source composition, signed device archive/export metadata, codesign/profile/appID/build5, production HTTPS origin and absence of local test routing, and bounded device install/launch metadata. Build may install/launch through normal device tools; never uninstall or erase existing app data. Native archive uses the same previously accepted personal-team device-test entitlement configuration; no APNs/store/distribution acceptance is implied.

Post-deployment independent QA completes one bounded read-only release identity/public webexport/sourceparity and artifact/install verdict. No production message/confirmation/preference/order/bot writes, protected FINN runner, account inspection, consent changes or ordinary-user coaching matrix are part of this goal. App automatic loading behavior is not promoted to a zero-network-writes claim. Installed/launch evidence does not prove every physical UI flow, fonts, clipping or rotation. If the device is unavailable or locked, preserve a ready signed artifact and report that installation remains pending.

## Coordination

CFO root temporarily released its main/deployslot and performs only isolated WIP diagnostic work. Preserve its20539and123b historical NOT_ACCEPTED/BLOCKED findings and evidence; this client UI change does not repair or accept them. Freeze finalmain/deploy through independent boundedQA, then send immutable main/liveSHA, client/backendtrees, CI/deploy/binary/install/verdict and explicit slotrelease. No new CFO WIP source is included. Later measured evidence remains on this separate branch, never a docs-onlymainpush.
