# SEC Studio release handoff (not approval)

The production release gate remains pending. Do not publish or sign an
unreviewed candidate. The following sequence avoids a circular source hash:

1. Prepare the versioned release source with VERSION=2.0.0, gate pending.
2. Assemble the source bundle from that exact tree including all reviewed
   third-party sources and notices. Verify its manifest and license obligations.
3. Only after approval, set the release gate and source SHA-256. No tracked
   file other than the gate may change between the source snapshot and the
   release commit; the CI verifier compares every archived application file.
4. Stage a non-prerelease GitHub draft v2.0.0 targeting the exact approved
   release commit, with only the reviewed source archive named
   SeirenEmoteController_Source_2.0.0.zip. The draft must remain unpublished.
5. The main Windows installer workflow retrieves the reviewed source, verifies
   its digest, internal manifest and application source against HEAD, and
   builds using system VC Runtime and the pinned dependency versions. The
   draft job adds the exact installer and alias, refusing different assets.
   If a main push precedes draft staging, manually dispatch the workflow
   on main after the draft is staged.
6. Verify clean-machine install/upgrade and production signing separately.
   Sign & Publish Release remains protected by the production-release
   environment and the same release gate. It supports a successful manual
   main installer build for Studio. Do not invoke publication until authorized.

Non-main Studio builds without the approved archive are smoke-only.
The existing 1.x workflow uses the legacy build path.
