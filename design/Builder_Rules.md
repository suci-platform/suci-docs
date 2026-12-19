# Rules for every Sūci builder

- **Your lane.** You work only in the folder named in your brief. A server lane is a git worktree with its own branch, and other builders work in the other worktrees at the same time.
  - Do not commit, push, merge, rebase or change git config. The lead reviews each lane and merges it.
  - No AI attribution anywhere.
- **Files you share with other lanes.** Do not edit `db/suci-schema.sql`, `CHANGELOG.md`, `java/pom.xml` or `ServerConfiguration.java`. If you need a change there (a column, a dependency, a bean), write it in your report and the lead makes it. Wire your own beans with `@Component` or `@Configuration` classes in your own package.
  - Put your tests in **new** test classes. Do not add to `SuciServerTest`: copy its setup pattern into your own `*ServerTest`.
- **Building.** From `<lane>/java`, always run:
  `JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64 TMPDIR=$PWD/build-tmp SUCI_TEST_DB_URL=jdbc:postgresql://localhost:55432/postgres SUCI_TEST_DB_USER=postgres SUCI_TEST_DB_PASSWORD=t SUCI_TEST_RELAY_DB_URL=jdbc:postgresql://127.0.0.1:55433/postgres SUCI_TEST_S3_ENDPOINT=http://127.0.0.1:19900 SUCI_TEST_S3_ACCESS_KEY=suci-s5-test SUCI_TEST_S3_SECRET_KEY=$(cat ~/suci-bench-scratch/demo/minio-secret) HEAVY_TIMEOUT=45m ~/.cache/drishti-lanes/heavy.sh nice -n 10 ./mvnw -o -Dmaven.repo.local=$HOME/suci-bench-scratch/lake-m2 ...`
  - Use `verify` with `-pl <module> -am` and `-Dtest=...` while you iterate.
  - **Never `install`.** The local repository is shared by every lane.
  - End with one full `verify` (the count your brief gives). Everything must pass.
  - `heavy.sh` queues you behind other builds; that is expected.
- **Temporary files and the machine.**
  - Never write to `/tmp` or `~/.m2`.
  - Ports 19480 and 19490 are the owner's demo; 17480 and 18480 belong to another product. If you need a running server, use the port in your brief and stop it by its PID.
  - Never kill a process you did not start.
  - Drop any database you create and delete your scratch files.
- **Rules of the product.**
  - Audit outcomes are exactly `ALLOWED`, `DENIED` or `FAILED`.
  - A node the caller cannot see answers 404, never 403.
  - A count never includes something it hides.
  - Errors are one plain sentence.
  - Comments say why, not what.
- **Your report** covers: the files you changed, the final test count, anything you need from the lead (shared-file changes), the text for a CHANGELOG entry, and any deviation from the contract.
- **Relay tests have their own PostgreSQL** (`suci-relay-test`, 127.0.0.1:55433, in memory). The graph outbox relay waits for the server-wide snapshot horizon, so on the shared server another lane's long transaction would stall it.
