# L92 Labs

[Project directory](https://l92-labs.com) · [Organization profile](profile/README.md)

## Contributing

Open a pull request against the project you want to change. Follow its setup guide, describe the behavior you tested and include screenshots for interface changes. Use synthetic examples and omit credentials and private deployment details.

## Releases

Projects that call the [release workflow](.github/workflows/release.yml) publish a GitHub release when a maintainer pushes a stable tag such as `v1.2.3` on a commit from main. Confirm CI passed on the intended commit before tagging. Container projects also publish the matching numbered image to GHCR. The workflow leaves the latest image tag unchanged. Native desktop and cross-platform binary projects use their own packaging workflows.

## Sync reviewed changes between independent histories

Use Python 3.10+, Git and Gitleaks 8. Review the source commits first. In a clean target checkout, create a feature branch. Select individual text files from one logical change.

```sh
python3 tools/sync.py ../source ../target HEAD~1 HEAD src/index.ts
```

Inspect the entire diff locally, including configuration, private references and license changes. Gitleaks is an additional check. To stage those exact changes, repeat the command with the printed `--approve` digest. The digest binds the patch to the target path and commit. Conflicts stop the operation. Reconcile divergent files manually.

Run the target project's tests and inspect `git diff --cached`. Commit with a public-safe summary and open a PR. The tool never imports the source history, commits, pushes or contacts GitHub. Keep deployment files, secrets and internal notes out of public PRs. To sync in the reverse direction, swap checkouts and choose the corresponding source revisions.
