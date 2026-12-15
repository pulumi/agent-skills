---
name: pulumi-overview
description: Use this skill for any task that creates, modifies, inspects, or destroys cloud infrastructure or SaaS configuration, from a single resource to full multi-resource projects, across providers in the Pulumi ecosystem. A typical project spans many providers (AWS or Azure or GCP, Kubernetes, Cloudflare, Auth0, Datadog, Vercel, and others), and Pulumi drives them through one CLI, one state model, and one credential layer. Trigger even when the user does not name Pulumi; phrasings like "deploy this app," "provision a database," "stand up a VPC," "configure Auth0," "set up Datadog monitoring," or "tear down staging" qualify. Also trigger for tasks that migrate, port, or convert existing infrastructure code (Terraform, CloudFormation, CDK, Bicep, ARM) to Pulumi. Do not trigger for application runtime code that reads or writes data via cloud SDKs; that is application code, not infrastructure.
---

# Pulumi

Pulumi is a tool for creating and managing cloud infrastructure: virtual machines, storage, Kubernetes clusters, databases, anything from any provider. You write a program, Pulumi previews what would change, then applies it. This skill covers a Pulumi project, then the Pulumi Cloud features you add to a project, and routes to the specialized skills for work it does not cover in depth.

## Where to start

| Part | What it is | When to use |
|------|------------|-------------|
| Pulumi project | A program in Python, TypeScript, Go, C#, or Java | Any task that creates, changes, or destroys infrastructure |
| Pulumi Cloud | ESC, policy, deployments, drift, schedules | Governance, secrets, scheduled and hosted runs |

A request to provision a VPC with subnets and a Kubernetes cluster is project work. A request for nightly drift detection on an existing stack is Pulumi Cloud work on a project that already exists.

Converting existing infrastructure code from another tool (Terraform, CloudFormation, CDK, ARM, or Bicep) is a separate path: route straight to the migration skills listed in the table at the end.

Before you start, find out what is already in the directory. If you can inspect the filesystem, do so. If you cannot (restricted agent contexts), ask the user whether the directory has an existing Pulumi project. Ask before you run any Pulumi command other than `npx pulumi version` or `npx pulumi whoami`.

If the directory has a `Pulumi.yaml`, work in that project: add or change resources in its program, and do not create a second project. If it has none, create a project, even for one resource; see Bootstrapping below.

### First invocation and login

The canonical invocation is `npx pulumi <command>`. It works on any machine with Node.js and network access, and requires no prior Pulumi setup. `npx pulumi` does not use a `pulumi` that is already installed: on first use it downloads its own copy of the CLI, at the version of the npm package. If the user or the project already uses an installed `pulumi`, or the download fails, run `pulumi <command>` directly, and check that `pulumi version` reports v3.273.0 or newer, because the login behavior below depends on it. `npx pulumi version` does not touch Pulumi Cloud, and `npx pulumi whoami` never creates an account, so use them to check the CLI and the login state.

In an agent context without saved credentials, a command that needs Pulumi Cloud fails with a message that the command requires logging in. Ask the user to run `pulumi login`. Never fall back to `pulumi login --local` or set `PULUMI_CONFIG_PASSPHRASE`; both silently change the user's setup.

The CLI creates a temporary agent account, instead of failing, only when the environment variable `PULUMI_ENABLE_AUTOMATIC_AGENT_SIGNUP` is set. Do not set it yourself; that is the user's choice. While an agent account is in use, the CLI prints a block to stderr after every command. The block starts with `PULUMI_EPHEMERAL_AGENT_ACCOUNT` and contains `CLAIM_URL=<url>`. Surface that claim URL to the user immediately and again in the final response, since it is the only way the user takes ownership of the account; a session that ends without it leaves resources stranded in the cloud. Tell the user to claim the account after your work is finished, because claiming locks the organization while the claim runs. The access token expires in 3 days and the claim URL stays valid for 30 days; Pulumi Cloud sets both, so surface whatever validity the block reports.

Agent credentials are written to `/tmp/.pulumi/credentials.json`, and the claim metadata, including the claim URL, to `/tmp/.pulumi/agent-claim.json`. If you missed the block, read the URL from that file. If the claim URL changes during a session, a second account was created; surface the most recent URL and tell the user.

Provider credentials are separate from Pulumi Cloud credentials. Providers read them from the same environment variables the provider's native CLI uses (`AWS_PROFILE`, `CLOUDFLARE_API_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`). If they aren't set, ask the user before invoking commands that call out to the cloud. If a command fails with a provider authorization error, look up that provider's required credentials or configuration and have the user supply them rather than guessing at the cause. ESC is the durable place to keep them.

---

## Pulumi projects

A Pulumi project is code in Python, TypeScript, Go, C#, or Java that describes a set of resources and their dependencies. Match the user's existing codebase language when one is present; default to TypeScript otherwise.

Before writing any non-trivial program, use skill `pulumi-best-practices`, which covers `Output<T>` and `apply()` usage, passing outputs directly as inputs, component structure and parenting, secrets hygiene, and safe refactoring with `aliases`.

### Bootstrapping

The quickest way to start a project is with a template, though you can scaffold one by hand if you prefer. `pulumi new` refuses a directory that is not empty, so in a repository that has other files, create the project in a new, empty subdirectory such as `infra/`. Pass `--yes` to accept the defaults when you cannot answer prompts.

```bash
npx pulumi new aws-typescript
npx pulumi new gcp-go
```

Templates set up the working directory, `Pulumi.yaml`, an initial stack, the language's package manifest, and a starter program. Browse the full catalog with `npx pulumi template list`, or filter by name with `npx pulumi template list --name <filter>`.

### Core lifecycle

The lifecycle commands work the same across languages:

```bash
npx pulumi preview      # show what would change
npx pulumi up           # apply
npx pulumi refresh      # reconcile state with cloud reality
```

Always run `preview` before `up`; it shows what will change and costs nothing. To see what a stack manages, run `npx pulumi stack` for its resources and `npx pulumi stack output` for its outputs.

In a new clone, git worktree, or CI checkout, run `npx pulumi install` before the first `preview`. It installs the language dependencies and provider plugins the project needs. If the project imports local packages, build them first. A preview that fails with "the Pulumi SDK has not been installed" or "Cannot find module" means this step was skipped, not that the code is wrong. After you change code, compile it before you preview: `npx tsc --noEmit` for TypeScript, `go build ./...` for Go, `dotnet build` for C#.

Run an untargeted `preview` or `up` by default. Use `--target` only when you need to limit a change, and follow these rules:

- Copy each URN from `npx pulumi stack --show-urns`. Do not build URNs by hand: a child resource's URN includes its parent's type, joined with `$`.
- Put each URN in single quotes, so the shell does not expand `$`.
- If the change touches resources outside the list, read what an untargeted `preview` does to them. If it would delete or replace them, ask the user before you add them or use `--target-dependents`.
- After you change a provider's version or configuration, run one untargeted `up` first. A targeted run fails when a resource outside the target list uses the changed provider.

When a preview or update fails, use skill `pulumi-debug-failed-operation`.

`pulumi destroy` tears down every resource in the stack. The Pulumi docs call it "generally irreversible"; never invoke without explicit user confirmation of the stack name.

### Stacks and config

A stack is an isolated instance of a project. A common pattern is one stack per environment, named `dev`, `staging`, and `prod`.

```bash
npx pulumi stack init dev
npx pulumi stack select prod

npx pulumi config set aws:region us-west-2
npx pulumi config set --secret dbPassword "..."
```

Read configuration values from inside the program with the SDK's `Config` object; the exact operation names vary by language, so refer to the per-language examples at https://www.pulumi.com/docs/iac/concepts/config/#code. Use skill `pulumi-best-practices` for `Output<T>` / `apply()` usage and broader secrets hygiene.

When you add a `config.require` call, or a provider that needs config, set the key for every stack of the project in the same change. Check with `npx pulumi config -s <stack>` for each stack. When a program reads another stack's output through a `StackReference`, deploy the stack that exports the output before the stack that reads it. Ask the user before you deploy a stack they did not ask you to deploy.

A stack only touches resources tracked in its state, so removing a resource from your program causes `pulumi up` to delete it from the cloud. Set `protect: true` on anything you cannot afford to lose. A protected resource then blocks any change that would delete or replace it. When you rename it or move it under a new parent, add an alias so it keeps its identity. To delete it, use skill `pulumi-best-practices`.

To manage a resource that already exists in the cloud, do not declare it as new. From inside the project, run `npx pulumi import` with the resource's full type token, a name, and its cloud id, for example `npx pulumi import aws:s3/bucket:Bucket assets my-data`. Import records the resource in the stack's state and generates its program code; move that code into your program. To adopt several at once, pass them in a bulk `--file`.

For the full IaC reference, see https://www.pulumi.com/docs/iac/.

---

## Pulumi Cloud: governance and operations

A project can use Pulumi Cloud for more than state. ESC holds the credentials for every provider a project touches and brokers them into runs and shells. Policy enforcement, hosted execution, drift detection, scheduled operations, and audit round out the surface.

### ESC: environments, secrets, configuration

An ESC environment composes secrets and configuration from cloud secret managers, OIDC-vended credentials, and other ESC environments into a single resolved bundle that programs and stacks consume.

```bash
npx pulumi env init my_org/aws/prod
npx pulumi env set my_org/aws/prod aws.region us-west-2
npx pulumi env open my_org/aws/prod
npx pulumi env run my_org/aws/prod -- aws s3 ls
```

**Where the provider supports it, vend cloud credentials through OIDC rather than static keys in environment YAML.** OIDC trust policies, IdP registration, and rotation patterns live in `pulumi-esc`; use skill `pulumi-esc` rather than invent ESC YAML by hand.

`env open` resolves and prints live credentials, so avoid capturing its output into logs or transcripts. Prefer `env run -- <command>`, which injects the credentials into the child process rather than printing them.

### Policy

Pulumi Policies runs policy packs against the resource graph at preview and update time. A policy can reject the deployment, require approval, or annotate resources with findings; enforcement happens before any cloud API call.

```bash
npx pulumi policy new aws-typescript          # scaffold a pack from a policy template
npx pulumi policy publish my_org              # the pack name comes from PulumiPolicy.yaml
npx pulumi policy enable my_org/<pack-name> latest --policy-group production
```

Policies are written in TypeScript or Python, the same languages you use for programs.

### Deployments

Pulumi Deployments runs `pulumi up`, `preview`, and `destroy` in Pulumi-managed infrastructure rather than on the local machine. Use it for CI without maintaining your own runners and for any operation that needs to run server-side.

```bash
npx pulumi deployment run update --stack my_org/proj/prod
```

The target stack must already exist; a wrong `--stack` value can prompt to create a new stack rather than fail.

### Drift detection and scheduled operations

Drift detection compares stack state against the cloud and reports anything that has diverged. For an ad-hoc local check, run a refresh in preview-only mode. Pulumi Cloud schedules operations on a cron (times are UTC), including a purpose-built drift kind.

```bash
# Ad-hoc local drift check
npx pulumi refresh --preview-only

# Scheduled drift detection (detection only)
npx pulumi stack schedule new --kind drift --cron "0 0 * * *"

# Scheduled secret rotation for an ESC environment
npx pulumi env schedule new my_org/aws/prod --cron "0 0 1 * *"
```

A schedule is standing automation that keeps running after the session ends, so confirm the operation, cadence, and stack with the user before creating one. Two kinds act without a human in the loop: `--kind drift --auto-remediate` runs `pulumi up` on detected drift, and `--kind ttl` destroys the stack at a set time. Default to detection-only unless the user asks for remediation.

### Further reading

- ESC: https://www.pulumi.com/docs/esc/
- Pulumi Policies: https://www.pulumi.com/docs/insights/policy/
- Deployments: https://www.pulumi.com/docs/pulumi-cloud/deployments/
- Drift detection: https://www.pulumi.com/docs/pulumi-cloud/deployments/drift/

---

## Reference

When you are uncertain about a CLI flag, command shape, or resource property, look it up rather than guess. `npx pulumi <command> --help` documents every flag and subcommand from the CLI itself. The full reference, provider catalog, and conceptual documentation live at https://www.pulumi.com/docs.

Before you write properties for a resource that is new to this session, run `npx pulumi package info <pkg> --module <mod> --resource <Type>` to list its inputs and outputs with descriptions. Reach for `npx pulumi package get-schema <pkg>` only when you need the nested type definitions that `info` does not expand; for a large provider the schema runs to tens of MB, so do not read it whole.

---

## Routing to specialized skills

When the work moves into territory another skill covers in depth, hand off to that skill rather than reinvent its content.

| Skill | Load when |
|---|---|
| `pulumi-best-practices` | Writing any non-trivial Pulumi program |
| `pulumi-component` | Packaging or consuming `ComponentResource` abstractions |
| `pulumi-esc` | Defining ESC environments, OIDC trust policies, or rotation |
| `pulumi-automation-api` | Embedding Pulumi inside another program (IDP, custom CI) |
| `provider-upgrade` | Upgrading a provider package version in a stack without unintended changes |
| `package-usage` | Auditing which stacks across the org use a package and at what versions |
| `pulumi-context-api` | Relationship and impact-analysis questions across the org's infrastructure graph |
| `pulumi-terraform-to-pulumi`, `pulumi-cdk-to-pulumi`, `cloudformation-to-pulumi`, `pulumi-arm-to-pulumi` | Migrating from those tools |

An agent only sees the skills the user installed, so a referenced skill may not be present. `pulumi-best-practices`, `pulumi-component`, `pulumi-esc`, `pulumi-automation-api`, `provider-upgrade`, `package-usage`, and `pulumi-context-api` ship in the same `pulumi` plugin as this skill, so they are available whenever this one is. The migration skills install separately through the `pulumi-migration` plugin and may be absent. When a referenced skill is available, load it. When it is not, do not stall or treat the gap as an error: continue with the guidance in this skill and the docs at https://www.pulumi.com/docs, and tell the user which skill or plugin covers the work in depth.
