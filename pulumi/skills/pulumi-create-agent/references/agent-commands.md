# Agent commands

Use this path when the CLI has the `pulumi agent` commands. Otherwise use [API contract](cli-contract.md) for every step.

Pass `--org ORG` with the verified organization on every command; without it the command uses the default organization. Pass `--output json` when reading values.

| Command | Purpose |
| --- | --- |
| `pulumi agent list` | Find existing names and verify active roster membership (`definitions[]`) |
| `pulumi agent new NAME` | Create the saved agent |
| `pulumi agent get NAME` | Read the saved settings |

## Steps that still use `pulumi api`

The `pulumi agent` commands take role and integration IDs but do not list them. Follow [API contract](cli-contract.md) for:

- `ListRolesByOrgIDAndUXPurpose` and `GetRole`, to choose a role and check its grants.
- `ListAgentIntegrations`, to find connected MCP integrations. The same failure rule applies: if integration discovery fails, stop before creation and save a draft.

## Map the proposal to flags

| Setting | Flag |
| --- | --- |
| Name | Positional `NAME`: lower-case letters, digits, and hyphens, unique in the organization |
| Display name | `--name`: sets `displayName`; the positional `NAME` sets `name` |
| Purpose | `--purpose` |
| Saved instructions | `--instructions-file FILE` |
| Role | `--role ROLE_ID` |
| MCP integrations | `--integration ID`, repeated per integration, or `--no-integrations` |
| Approval mode | `--approval-mode` with `manual`, `balanced`, or `auto` |

Set the role, the integration selection, and the approval mode explicitly. Without `--role`, Pulumi Cloud gives the agent a read-only role: the organization's Reader role, or a read-only role that it generates. With neither `--integration` nor `--no-integrations`, the agent inherits all organization integrations. Without `--approval-mode`, runs are auto-approved.

Write the literal instructions to a file and pass it with `--instructions-file`, so the shell cannot alter the text.

## Create and read back

`pulumi agent new` has no dry run. The displayed configuration and the command below are the review step, so build the command only from the displayed values:

```sh
pulumi agent new NAME --org ORG \
    --name 'DISPLAY NAME' --purpose 'PURPOSE' \
    --instructions-file instructions.md \
    --role ROLE_ID --integration INTEGRATION_ID \
    --approval-mode manual --output json
```

The command prints the saved agent. Retain `id`, then verify with `pulumi agent get NAME --org ORG --output json`. The command reads the active roster, so a successful `get` confirms membership.

Compare `name`, `displayName`, `purpose`, `customInstructions`, `roleId`, `enabledIntegrations`, and `approvalMode` with the proposal. The JSON output omits unset fields: a missing `enabledIntegrations` means the agent inherits all integrations, and `[]` means none. `pausedAt` appears only when the agent is paused.

Follow the creation skill's recovery guidance if the command times out or the saved values differ. Do not correct a mismatch with `pulumi agent edit` or `pulumi agent remove` before reporting it.
