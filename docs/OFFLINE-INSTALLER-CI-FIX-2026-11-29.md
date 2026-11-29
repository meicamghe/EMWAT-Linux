# Ubuntu 26.04 offline installer CI failure — 2026-11-29

## Run reviewed

- Workflow: Ubuntu 26.04 offline installer
- Run: [#5 / 46256875301](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46256875301)
- Branch: `work/parallel-closure-2026-11-28`
- Commit tested: `3706ed162f83bb8931d13e308a05b8d0f241b87f`

## Observed result

The shell syntax validation passed. The dependency-complete offline bundle build passed. The install step then installed `emwat-linux (0.1.0)` inside a clean Ubuntu 26.04 amd64 container running with Docker networking disabled. The installer itself printed:

`EMWAT Linux offline installation completed.`

The subsequent version assertion failed with:

`bash: line 3: Version: unbound variable`

The workflow had passed `-f="${Version}"` to the inner Bash script. Because that script runs with `set -u`, Bash expanded `Version` as an unset shell variable before `dpkg-query` could receive the intended dpkg format token.

## Fix committed

Commit: `20642bd2f7a177a3cfa5bbc71ce064565ec3d2f8`

The workflow now escapes the dollar sign in the inner command:

```bash
dpkg-query -W -f="\${Version}" emwat-linux | grep -Fx 0.1.0
```

This preserves the literal `${Version}` token for `dpkg-query`. The workflow is configured to run on pushes that change this workflow file, so the follow-up result must be read from the new run before calling the offline installer green.

## Scope and limitations

- This failure was in the CI version-check command, not in dependency resolution or package installation.
- The successful install output is evidence that the package installed in that test container; the overall job remains failed until the corrected version assertion, doctor check, and executable checks pass.
- The test is Ubuntu 26.04 amd64 only. It does not establish support for other Ubuntu versions or architectures.
- No live Almas browser round-trip is covered by this workflow.
