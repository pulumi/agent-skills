# Common failures

Each entry is headed by the error text it matches and gives the steps to take.
Entries are grouped by where the fix belongs. The last two groups cover errors whose
cause is in the deployed system, a policy, the engine, or an interrupted run. Match on
the first real error, after you set aside the symptom lines listed in the skill. An
entry tells you where to look first; confirm the cause before you act on it.

## Contents

- **The command:** target not found; not specified in `--target` list; provider not
  registered with `--target`; violates plan.
- **The stack config and other stacks:** missing required configuration; required
  output or unknown stack in a `StackReference`.
- **The workspace:** SDK or module not installed; `ENOENT` or missing build output;
  toolchain missing; package version mismatch; plugin not found.
- **The state:** protected resource; already exists; not found but still in state;
  unreachable Kubernetes cluster; bad provider state; `412` or concurrent change.
- **The environment:** credentials; secrets provider key; `AccessDenied` or `403`;
  account ID not allowed; quotas, limits, and throttling.
- **Resources that do not become ready:** Kubernetes and Helm readiness; server-side
  apply conflict; ECS and container startup; invokes that run user code.
- **Policies, engine errors, and interrupted runs:** policy violations; crashes and
  panics; `KeyboardInterrupt` or `context canceled`.

## The command

### `Target '<urn>' could not be found in the stack`

The URN passed to `--target` does not match a resource in the state. Do not build
URNs by hand.

1. List the URNs with `pulumi stack --show-urns` and copy the one you need. A child
   resource's URN contains its parent's type, joined with `$`, so a URN built from
   the resource name alone does not match.
2. Put the URN in single quotes. In double quotes or unquoted, the shell expands
   `$` and changes the URN.
3. A URN that contains `[secret]` was copied from masked output and can never
   match. Copy it from `pulumi stack --show-urns`. If the resource name itself comes
   from a secret value, target its parent or run without `--target`.
4. If the resource is not in the state yet, run without `--target`.

### `... will be destroyed but was not specified in --target list` or `... not specified in --target list`

The targeted change affects a resource that is not in the target list. First read
what the change does to that resource in an untargeted `pulumi preview`. If the
resource would be deleted or replaced, stop and ask the user whether that is
intended; the error is often the only thing that stopped an unwanted delete. Only
after the user confirms, add the URN to `--target`, add `--target-dependents`, or run
without `--target`. Do not edit the program to hide the dependency.

### `provider <urn> for resource <urn> has not been registered yet, this is due to a change of providers mixed with --target`

The program now uses a different provider (a new provider version, or changed
provider configuration) and the run used `--target`. A resource outside the target
list still uses the old provider, and a targeted run cannot move it to the new one.
Run one update without `--target`, after you check its preview, then targeted runs
work again. If an untargeted update is not acceptable, revert the provider change.

### `resource <urn> violates plan` or `expected resource operations for <urn> but none were seen`, with no other error

The run applied a saved update plan (`--plan`), and the program or the cloud changed
after the plan was made. Make a new plan with `pulumi preview --save-plan <file>`
and review it, or run without `--plan`. When another error is present, these lines
are only its consequence.

## The stack config and other stacks

### `Missing required configuration variable '<key>'`, `Provider is missing a required configuration key`

The program calls `config.require`, or a provider needs a key, and the stack does
not set it.

1. Run `pulumi config -s <stack>` and compare with another stack of the same
   project that works. Check the ESC environments the stack imports in
   `Pulumi.<stack>.yaml`.
2. Set the key for this stack, in the stack's config file or in its ESC
   environment. For a provider key, such as `aws:region` or a SaaS provider's API
   key, set the provider config, as a secret when it is a credential.
3. Do not invent a value. Ask the user when the value is a secret, an account or
   project ID, or an output of another system, such as an image digest from CI.

### `Required output '<name>' does not exist on stack '<stack>'`, `unknown stack '<stack>'`, or a missing key when the program reads a `StackReference` output

A `StackReference` reads another stack. Check both sides before you change
anything:

1. Run `pulumi stack output -s <org>/<project>/<stack>` for the referenced stack.
2. Search the referenced project's code for the export of that output name. Check
   that the code on the branch the referenced stack deploys from exports it.
3. If the export is in that code but the stack was not deployed since, the stack
   must be deployed first. Ask the user before you deploy it, and never deploy a
   production stack or code from an unmerged branch without their confirmation.
4. If the export is not in the code, or the name differs, fix the name in the
   reading program, or add the export to the referenced project.
5. If the stack does not exist, check the fully qualified name in the program and
   in config.

## The workspace

### `It looks like the Pulumi SDK has not been installed`, `Cannot find module`, `ModuleNotFoundError`, `No module named`, `TS2307`

The program's dependencies are not installed, or a local package it imports is not
built. This is common in a new git worktree or a fresh CI checkout. Run
`pulumi install` in the project directory, and build any workspace package the
program imports. Do not change import statements to work around a missing install.

### `ENOENT`, `FileNotFoundError`, or a missing archive or asset path

The program reads a file that a build step makes, such as a bundled Lambda archive
or a generated settings file, and the step did not run in this checkout. Run the
build step, then preview again. Change the path only if the code points at the
wrong place.

### `could not find node on the $PATH`, `executable file not found`, `error creating virtual environment`

The language toolchain is missing or is the wrong version. Install it, or select the
version the project pins (`.nvmrc`, `.python-version`, `go.mod`, `global.json`).

### `module '<pkg>' has no attribute`, `has no exported member`, `Unable to compile TypeScript`, a crash in the compiler

The code and an installed package disagree. Find which side is wrong before you
change either:

1. Compare the installed version with the lock file. If they differ, run
   `pulumi install` to restore the locked versions.
2. If the code uses an API that the locked version does not have, read the
   package's changelog. Either upgrade the package or change the call to the API the
   locked version has. Do not downgrade a provider only to make code compile.
3. If a provider package needs a newer `pulumi` core SDK, upgrade the core SDK.
4. A type error that says a type is not assignable to a type with the same name
   means two copies of one package are installed. Remove the duplicate.
5. A TypeScript compiler crash after a TypeScript upgrade means the project's
   `typescript` version is not supported. Pin the supported version.

### `Could not automatically download and install resource plugin` or `no resource plugin ... found`

The provider plugin is not available in this environment, often because automatic
plugin download is turned off or there is no network access. Install it with
`pulumi plugin install resource <name> <version>`, or allow the download. If the
error says the version or package could not be found (`404`), the package name or
version is wrong or not published: check the spelling and the registry instead of
installing.

## The state

### `resource "<urn>" cannot be deleted because it is protected` or `unable to replace resource ... as it is currently marked for protection`

The program no longer declares a protected resource, or it changes a property that
forces a replacement. Find out why before you do anything else:

1. If the resource was renamed or moved under a new parent, the program declares it
   under a new URN. Add an alias for the old URN; use skill
   `pulumi-best-practices`. The resource is kept and the error goes away.
2. If a config value or a condition in the program dropped the resource, fix the
   config or the condition.
3. If a property change forces a replacement, decide with the user whether the
   replacement is acceptable. Usually the fix is to revert that property.
4. Only if the user confirms that the resource must be deleted, run
   `pulumi state unprotect '<urn>'`, then run the update. Say what will be deleted.
   Never unprotect as a first step: protection exists to stop exactly this delete.

### `already exists`, `AlreadyExists`, `EntityAlreadyExists`, `cannot create already existing resource`

An object with the same name or unique value exists in the cloud but not in this
stack's state. Find out who owns it before you act:

1. Check whether another stack manages it, for example by its tags or by searching
   the other stacks' state. Never import an object that another stack manages; that
   puts one object under two stacks.
2. If nothing manages it and it is the object the program means to manage, adopt it
   with `pulumi import` or the `import` resource option.
3. If it belongs to something else, a new Pulumi name does not help when the
   conflict is on the object's own name or unique value, such as a DNS record or a
   bucket name. Change that value, or ask the user how to resolve the conflict.
4. Do not delete the existing object.

### Not found while the resource is still in the state

The provider reports that a resource in the state no longer exists, because it was
deleted outside Pulumi. Run `pulumi refresh` for the stack, review what it removes,
and then run the update so the program creates the resource again.

### `failed to read resource state due to unreachable cluster`

The state has Kubernetes resources for a cluster that is gone or not reachable. If
the cluster still exists, fix the kubeconfig or the network path. If the cluster was
deleted on purpose, rerun with `PULUMI_K8S_DELETE_UNREACHABLE=true`, as the error
says, after the user confirms.

### `bad provider state`, `could not load provider`

The state refers to a provider that cannot be configured or loaded, often after a
provider config change or a failed earlier run. Read the nested error for the config
key at fault and fix that config. Use `pulumi refresh` after the config is fixed.

### `412`, `fingerprint`, `precondition failed`, `concurrent modification`

Another writer changed the object between the read and the write: another stack,
a controller, or a person. Find the other writer. Give the object one owner. Running
the operation again works only if the other write was a one-time change; ask before
you run `pulumi up` again.

## The environment

### Credentials: `No valid credential sources found`, `SSO session ... expired`, `failed to get shared config profile`, `Cannot assume IAM Role`, `gcloud auth application-default login`, `DefaultAzureCredential`

The run had no valid cloud credentials.

- An expired local sign-in: ask the user to sign in again (`aws sso login`,
  `gcloud auth application-default login`, `az login`). You cannot do it for them.
- A profile that does not exist: check `aws:profile` in the stack config and the
  `AWS_PROFILE` variable against the profiles the user has.
- A role that cannot be assumed: check the role's trust policy and the identity that
  assumes it.
- In CI: check the OIDC role or the ESC environment that the stack imports.

Do not add credentials to the code.

### `constructing secrets manager`, KMS or key vault errors when the stack loads

The stack encrypts its secrets with a cloud key, and the current identity cannot use
that key. Give the identity access to the key the stack's `secretsprovider` names,
or run as an identity that has it. This is not a resource permission.

### `AccessDenied`, `AuthorizationFailed`, `PERMISSION_DENIED`, `Forbidden`, `403`

Find out why before you grant anything:

1. Check that the run used the identity meant for deployments. A read-only role, a
   wrong profile, or a wrong subscription is fixed by switching identity, not by
   adding permissions.
2. Read which principal the error names. It can be the identity that runs Pulumi,
   or a role that a resource itself uses, such as a role passed to a managed
   service. If the error names no principal, the cause is often the scope of an API
   token; check the token's scopes.
3. A `403` that says `rate limit` is throttling; see quotas below.
4. If the denied action is a delete or a replace, first check in the preview that
   the delete is intended.
5. Ask the user before you change permissions on a principal or policy they did not
   ask you to change. Never turn off a security control, such as local
   authentication or encryption, to make a call succeed.

### `account ID not allowed`

The provider's `allowedAccountIds` rejected the credentials. The run used the wrong
account. Fix the credentials or profile; do not widen the allow list.

### Quotas, limits, and throttling

Read which kind of limit the error names:

- A rate limit (`TooManyRequests`, `Throttling`, `Rate exceeded`, `rate limit`)
  resets with time. Run the preview again, and lower the number of parallel
  operations with `--parallel`. Ask before you run `pulumi up` again.
- A count or capacity limit (`LimitExceeded`, a quota, a maximum number of objects,
  no capacity for a size) does not reset. Find what uses the limit and remove what
  is unused, request a higher limit, or choose another region or size. Running the
  operation again fails the same way.
- A fixed service limit, such as a maximum package size, cannot be raised. Change
  the input so it fits the limit.
- A rate limit while the CLI looks up a plugin version comes from the GitHub API.
  Pin the provider version in the project, or set `GITHUB_TOKEN`.

## Resources that do not become ready

### Kubernetes: `failed to fully initialize or become live`, `timed out waiting to be Ready`; Helm: `failed to become available within allocated timeout`

Read the whole message first. If it holds a rejection from the API server, such as a
schema or validation error, that is the cause, and the fix is in the program's input.
Otherwise Pulumi waited for the workload and it never became ready, and the cause is
in the cluster. Run `kubectl get pods -n <namespace>`, `kubectl describe pod`, and
`kubectl logs --previous` for the failing pod, and `helm status <release> -n
<namespace>` for a release. Fix the image, the probes, the resource requests, or the
chart values. Raising the timeout or setting `skipAwait` hides the failure; it is
not a fix.

### `server-side apply field conflict`

Another field manager owns a field that the program sets. Find the other manager
in the error. Remove the field from one of the two owners. If the program must own
the field, follow the documentation link in the error to force ownership, after the
user agrees, because that overwrites the other manager's value.

### ECS: `waiting for ECS Service`; container services: `failed to start and listen on the port`, `startup probe`

Read the ECS service events or the revision logs. The container crashed or failed
its health check. Fix the image, the port, or the health check, not the Pulumi
resource.

### An invoke or resource that runs user code

When a function call or resource runs code of its own, such as invoking a Lambda
function or a `Command` resource, the real error is in that code's output or logs.
Read the function's logs, or the command's stderr after the command text.

## Policies, engine errors, and interrupted runs

### Policy violations

A `mandatory` policy violation fails the operation. Read the policy name and
message from the `policyEvent`. If the resource breaks the rule, change the resource
so it complies. If the policy is wrong for this resource, tell the user; do not
change the resource to satisfy a rule that does not apply. Ask the user before you
request an exception or change the policy.

### `panic`, `concurrent map`, `exited prematurely`, "this is always a bug", `Fatal error in`, `Check failed`

A provider, the Pulumi engine, or the language runtime crashed.

1. Read the stack trace for the resource and the input that was being processed.
   An unusual input, such as an empty value, often triggers the crash and can be
   changed.
2. A crash inside Node.js or another runtime (`Fatal error in`, `Check failed`)
   points to the runtime version. Use the version the project pins.
3. Otherwise run the preview again once; ask before you run `pulumi up` again. If
   it fails again the same way, check for a newer provider or CLI version that
   fixes it, and tell the user to report the crash upstream with the error text.

### `KeyboardInterrupt` or `context canceled`, with no earlier error

The run was stopped by a person, a CI timeout, or a cancel, and nothing else failed.
Check how long the run took. After a long wait, find what the run waited on, such as
a resource stuck creating or an output that never resolves. If that resource is
healthy now, run the preview again; if it is still stuck, fix it first. After a short
run, run the preview again. Ask before you run `pulumi up` again.
