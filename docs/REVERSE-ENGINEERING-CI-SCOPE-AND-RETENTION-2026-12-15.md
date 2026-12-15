# Reverse-engineering workflow scope and artifact retention

Updated: 2026-12-15

The static PE/TD32/ImageGear analysis workflows are intentionally separate from normal application regression workflows.

## Trigger policy

The following workflows run on push only when their actual static-analysis inputs, referenced analysis scripts, or workflow definitions change:

- `.github/workflows/emwat-parallel-reverse-engineering.yml`
- `.github/workflows/emwat-parallel-deep-followup.yml`

They no longer trigger for arbitrary `python/**` or `native/**` product source changes. The workflow_dispatch trigger remains available for intentional manual reruns.

Normal product code changes continue to use the dedicated Python bridge, GTK, UNO, native-core, Debian package and offline-installer workflows. The reverse-engineering workflows retain their native/Python regression jobs when the analysis pipeline itself is intentionally rerun.

## Artifact policy

Every artifact uploaded by these two workflows has an explicit 30-day retention period. This affects only newly uploaded artifacts; existing GitHub Actions artifacts are not deleted by this change.

## Regression contract

`python/tests/test_workflow_trigger_contract.py` verifies:
- both workflows keep `analysis-input/**` and manual dispatch;
- neither workflow reintroduces broad `python/**` or `native/**` push triggers;
- every upload-artifact step declares `retention-days: 30`.

This policy reduces duplicate static-analysis runs and storage churn without reducing normal product regression coverage.
