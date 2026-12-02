# Automation commands

Use this path when the CLI has the `pulumi agent automation` commands. Otherwise use [API contract](automation-cli-contract.md) for every step.

Pass `--org ORG` with the verified organization on every command, and `--output json` when reading values.

| Command | Purpose |
| --- | --- |
| `pulumi agent automation list` | Check existing automations (`automations[]`); add `--agent NAME` for one agent |
| `pulumi agent automation new` | Create a schedule or trigger |
| `pulumi agent automation get AUTOMATION_ID` | Read the saved configuration |
| `pulumi agent get NAME` | Read the agent's `id` and `pausedAt`; a deleted agent is not found |

## Requests that still use `pulumi api`

The commands cannot express these settings. When the request includes one, follow [API contract](automation-cli-contract.md) for that step:

- **Pause or resume.** No command changes `paused`. Use `UpdateAgentAutomationV2Paused`.
- **A CLI connection selection.** `automation new` sends no `task.cliIntegrations`, which enables all organization CLI connections. To select connections, or none, create the automation with `CreateAgentAutomationV2`.
- **Notification targets.** `automation new` sets none. To set them, create the automation with `CreateAgentAutomationV2`.
- **Webhook signature settings.** `automation new --webhook` sends only the sender kind, and Pulumi Cloud chooses the signature settings. To set `verifyWebhookSignature`, `webhookSignatureScheme`, or a sender-supplied `webhookSignatureCredential`, create the automation with `CreateAgentAutomationV2`.

## Map the settings to flags

| Setting | Flag |
| --- | --- |
| Name | `--name` |
| Saved agent | `--agent NAME` |
| Per-run instructions | `--prompt` |
| Schedule | `--schedule 'CRON'`: five-field UTC cron; production minimum interval is ten minutes |
| Stack events | `--stack-operation` with at least one each of `--stack ORG/PROJECT/STACK`, `--operation`, and `--result` |
| Webhook | `--webhook` with `generic`, `pagerduty`, `datadog`, `honeycomb`, or `sentry` |
| Quiet period | `--quiet-period SECONDS`, from 1 to 3600, default 30; not valid with `--schedule` |

Pass exactly one of `--schedule`, `--webhook`, or `--stack-operation`. That choice cannot change after creation. Always give the full stack name: a shorter name takes the project from the current directory. `--operation` accepts `update`, `preview`, `refresh`, `destroy`, `import`, `rename`, `detect-drift`, and `remediate-drift`. `--result` accepts `succeeded`, `failed`, and `canceled`.

## Create and read back

`pulumi agent automation new` has no dry run and creates an active automation. Write the per-run instructions to a file and pass them with command substitution, so the shell cannot expand `$`, backticks, or quotes in the text. Single-quote the other values. Show the command when choices remain unresolved or the user asked to review it, then run it once:

```sh
pulumi agent automation new --org ORG --name 'NAME' --agent AGENT_NAME \
    --prompt "$(cat prompt.txt)" --schedule '0 9 * * 1' --output json
```

Retain `id` from the output and read it back with `pulumi agent automation get AUTOMATION_ID --org ORG --output json`. Compare `name`, `task.agentDefinitionId` with the agent's `id`, `task.message.content`, `paused`, and `scheduleCron` or `trigger`.

Neither `pulumi agent automation get` nor `GetAgentAutomationV2` returns an empty `task.cliIntegrations` list, so a selection of no CLI connections reads back the same as all of them. Report that the selection cannot be verified after creation.

A webhook create prints `trigger.webhookURL` and `trigger.webhookSecret`. The secret is shown only once. Use [Webhook secrets](automation-webhook-secrets.md) and redirect the output to a protected file instead of displaying it.
